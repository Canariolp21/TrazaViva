/* Se compila dentro de la aplicación seguida (CModule de frida) y anota lo que hace con odbc32.dll. Solo mira.
   La aplicación espera mientras se ejecuta esto, así que aquí solo se copian bytes: los interpreta llamadas.py.
   Formato de cada anotación: tipo (u8), handle (u64) y sus campos, sin relleno. Un bloque es largo (i32, -1 = nulo) y bytes. */
#include <string.h>
#include <glib.h>
#include <gum/guminterceptor.h>
#include <gum/gummemory.h>

#define MAX_FILAS 100
#define MAX_COLUMNAS 100
#define MAX_PARAMETROS 1000
#define MAX_TEXTO 500
#define MAX_SQL (1 << 20)
#define MAX_COLA (16 << 20)    /* a partir de aquí se pierden llamadas */
#define MAX_DETALLE (1 << 20)  /* a partir de aquí no se copian más filas, solo se cuentan */

#ifdef WINDOWS_32
# define ODBC __attribute__ ((stdcall))
#else
# define ODBC
#endif

/* Mismo orden que FUNCIONES en agente.js */
enum { DRIVERCONNECT, BROWSECONNECT, CONNECT, DISCONNECT, PREPARE, EXECDIRECT, EXECUTE, TABLES, COLUMNS, PRIMARYKEYS,
  STATISTICS, PROCEDURES, ENDTRAN, TRANSACT, CANCEL, VISIBLES,
  FETCH = VISIBLES, FETCHSCROLL, EXTENDEDFETCH, PARAMDATA, ROWCOUNT, DESCRIBECOL, COLATTRIBUTE, COLATTRIBUTES, BINDCOL,
  BINDPARAMETER, GETDATA, SETSTMTATTR, MORERESULTS, CLOSECURSOR, FREESTMT, ALLOCHANDLE, ALLOCSTMT, FREEHANDLE };
enum { E_LLAMADA = 1, E_NOMBRE, E_FILA, E_VALOR, E_TOTAL, E_CIERRE, E_AFECTADAS, E_FIN_ESPERA, E_ERROR_FETCH, E_OLVIDO };

typedef struct { gshort num, tipo, es; gint tam; gpointer p, ind; } Bufer;
typedef struct { GArray * cols, * params; gint n, tam, paso, col, trozos; gpointer leidas; gboolean vista, espera, sin_filas; gint64 aviso; } Sentencia;
typedef struct { gboolean activa; gpointer a[10]; gint64 t0, reloj; GArray * nota; } Llamada;
typedef gshort (ODBC * Diagnostico) (gshort, gpointer, gshort, gpointer, gpointer, gpointer, gshort, gpointer);

extern gpointer diagnostico;
static GMutex cerrojo;
static GHashTable * sentencias;
static GArray * cola, * enviada;
static gint perdidas;   /* llamadas perdidas desde el último envío */

static void soltar (gpointer d) { Sentencia * s = d; g_array_free (s->cols, TRUE); g_array_free (s->params, TRUE); g_free (s); }

void init (void) {
  g_mutex_init (&cerrojo);
  sentencias = g_hash_table_new_full (NULL, NULL, NULL, soltar);
  cola = g_array_new (FALSE, FALSE, 1);
  enviada = g_array_new (FALSE, FALSE, 1);
}

void finalize (void) {
  g_hash_table_unref (sentencias);
  g_array_free (cola, TRUE);
  g_array_free (enviada, TRUE);
  g_mutex_clear (&cerrojo);
}

/* La llama agente.js cada poco: entrega lo anotado y deja la cola vacía. */
gpointer tomar (gint * largo, gint * perdidas_) {
  GArray * x;
  g_mutex_lock (&cerrojo);
  x = cola; cola = enviada; enviada = x;
  g_array_set_size (cola, 0);
  *perdidas_ = perdidas; perdidas = 0;
  g_mutex_unlock (&cerrojo);
  *largo = x->len;
  return x->data;
}

/* --- Escritura --- */
static void pon (GArray * o, gconstpointer p, gint n) { g_array_append_vals (o, p, n); }
static void pon8 (GArray * o, gint v) { guint8 x = v; pon (o, &x, 1); }
static void pon16 (GArray * o, gint v) { gint16 x = v; pon (o, &x, 2); }
static void pon32 (GArray * o, gint v) { gint32 x = v; pon (o, &x, 4); }
static void pon64 (GArray * o, gint64 v) { pon (o, &v, 8); }
static void cabecera (GArray * o, gint que, gpointer h) { gint64 x = 0; memcpy (&x, &h, sizeof (h)); pon8 (o, que); pon64 (o, x); }

/* Copia sin riesgo: si la dirección no vale, no copia nada (la aplicación puede dejar direcciones viejas).
   Es más lenta, así que lo que se acaba de escribir se copia directamente (segura = FALSE). */
static gboolean copiar (gconstpointer p, gpointer a, gsize n, gboolean segura) {
  if (p == NULL) return FALSE;
  if (segura) return gum_memory_read_into (p, n, a) == n;
  memcpy (a, p, n);
  return TRUE;
}
static gboolean leer (gconstpointer p, gpointer a, gsize n) { return copiar (p, a, n, TRUE); }

/* Bloque con `n` bytes, o hasta el cero final si n < 0. */
static void bloque (GArray * o, const guint8 * p, gint n, gint ancho, gint max, gboolean segura) {
  guint donde = o->len;
  gint32 l = 0;
  gboolean seguir = TRUE;
  if (p == NULL) { pon32 (o, -1); return; }
  pon32 (o, 0);
  if (n > max) n = max;
  while (seguir && l < (n < 0 ? max : n)) {
    guint8 trozo[256];
    gint queda = (n < 0 ? max : n) - l, pagina = 4096 - (gint) (GPOINTER_TO_SIZE (p + l) & 4095), m = MIN (queda, MIN (pagina, 256)), i;
    if (!copiar (p + l, trozo, m, segura)) break;
    pon (o, trozo, m);
    l += m;
    if (n < 0) {
      gchar * b = o->data + donde + 4;
      for (i = (l - m) / ancho * ancho; i + ancho <= l; i += ancho)
        if (b[i] == 0 && (ancho == 1 || b[i + 1] == 0)) { l = i; seguir = FALSE; break; }
    }
  }
  g_array_set_size (o, donde + 4 + l);
  memcpy (o->data + donde, &l, 4);
}

static void texto (GArray * o, gpointer p, gint n, gboolean w) { bloque (o, p, n < 0 ? -1 : MIN (n, MAX_SQL) << w, 1 + w, MAX_SQL, TRUE); }

static gint tamano (gint tipo) {
  switch (tipo) {
    case -7: case -28: case -6: case -26: return 1;
    case 5: case -15: case -17: return 2;
    case 4: case -16: case -18: case 7: return 4;
    case 9: case 91: case 10: case 92: return 6;
    case 8: case -25: case -27: return 8;
    case 11: case 93: case -11: return 16;
    case 2: return 19;
  }
  return 0;
}

/* Valor de un búfer: tipo C (i16), estado (0 valor, 1 nulo, 2 enviado por partes), largo indicado (i32) y bloque. */
static void valor (GArray * o, gint tipo, const guint8 * p, gint tam, gconstpointer pind, gboolean entrada, gboolean segura) {
  gssize ind = -3;
  gint n;
  if (pind != NULL && !copiar (pind, &ind, sizeof (ind), segura)) p = NULL;
  pon16 (o, tipo);
  pon8 (o, p == NULL || ind == -1 ? 1 : ind == -2 || ind <= -100 ? 2 : 0);
  if (ind > MAX_SQL) ind = MAX_SQL;
  pon32 (o, (gint) ind);
  if (p == NULL || ind == -1 || ind == -2 || ind <= -100) { pon32 (o, -1); return; }
  if (tipo == 1 || tipo == -8 || tipo == -2) {
    gint fin = tipo == 1 ? 1 : tipo == -8 ? 2 : 0;
    n = ind == -3 ? -1 : ind == -4 ? MAX (0, tam - fin) : ind < 0 ? 0 : (gint) ind;
    if (n > 0 && ind != -4 && !entrada && tam > 0) n = MIN (n, MAX (0, tam - fin));
    if (tipo == -2) bloque (o, p, MAX (n, 0), 1, 32, segura);
    else bloque (o, p, n, fin, (MAX_TEXTO + 1) * fin, segura);
  } else bloque (o, p, tamano (tipo), 1, 16, segura);
}

static Sentencia * sentencia (gpointer h) {
  Sentencia * s = g_hash_table_lookup (sentencias, h);
  if (s == NULL) {
    s = g_malloc0 (sizeof (Sentencia));
    s->cols = g_array_new (FALSE, FALSE, sizeof (Bufer));
    s->params = g_array_new (FALSE, FALSE, sizeof (Bufer));
    s->tam = 1;
    g_hash_table_insert (sentencias, h, s);
  }
  return s;
}

/* Si TrazaViva no da abasto se pierden anotaciones: nunca se frena la aplicación ni se llena su memoria.
   Tras la primera pérdida no se anota nada más hasta el siguiente envío, para no mezclar consultas. */
static gboolean cabe (void) { if (perdidas == 0 && cola->len < MAX_COLA) return TRUE; perdidas++; return FALSE; }

static void total (Sentencia * s, gpointer h) { if (cabe ()) { cabecera (cola, E_TOTAL, h); pon32 (cola, s->n); } }

static void cerrar (gpointer h) {
  Sentencia * s = g_hash_table_lookup (sentencias, h);
  if (s == NULL) return;
  if (s->vista) total (s, h);
  if (cabe ()) cabecera (cola, E_CIERRE, h);
  s->n = 0; s->vista = FALSE; s->col = 0; s->sin_filas = FALSE;
}

static void olvidar (gpointer h) {
  if (g_hash_table_remove (sentencias, h) && cabe ()) cabecera (cola, E_OLVIDO, h);
}

static void enlazar (GArray * lista, Bufer * b) {
  guint i;
  for (i = 0; i < lista->len; i++)
    if (g_array_index (lista, Bufer, i).num == b->num) { g_array_index (lista, Bufer, i) = *b; return; }
  g_array_append_vals (lista, b, 1);
}

static void leer_fila (Sentencia * s, gpointer h) {
  guint32 nuevas = 1;
  guint i, c;
  s->vista = TRUE;
  s->col = 0;
  if (s->tam > 1 && s->leidas != NULL && !leer (s->leidas, &nuevas, 4)) nuevas = 1;
  for (i = 0; i < nuevas && s->n + i < MAX_FILAS && !s->sin_filas; i++) {
    if (cola->len > MAX_DETALLE || !cabe ()) { s->sin_filas = TRUE; break; }
    cabecera (cola, E_FILA, h);
    for (c = 0; c < s->cols->len; c++) {
      Bufer * b = &g_array_index (s->cols, Bufer, c);
      gsize salto = s->paso ? s->paso : tamano (b->tipo) ? tamano (b->tipo) : b->tam;
      cabecera (cola, E_VALOR, h);
      pon16 (cola, b->num);
      valor (cola, b->tipo, (guint8 *) b->p + i * salto, b->tam,
          b->ind ? (guint8 *) b->ind + i * (s->paso ? s->paso : sizeof (gpointer)) : NULL, FALSE, TRUE);
    }
  }
  s->n += nuevas;
  if (s->n > MAX_FILAS) {
    gint64 ya = g_get_monotonic_time ();
    if (ya - s->aviso > 500000) { s->aviso = ya; total (s, h); }
  }
}

/* --- Llamadas --- */
#define CORTO(x) ((gshort) GPOINTER_TO_SIZE (x))
#define ENTERO(x) ((gint) GPOINTER_TO_SIZE (x))
#define BIEN(r) ((r) == 0 || (r) == 1)

static void anotar_error (GArray * o, gint r, gint tipo, gpointer h) {
  guint16 * d;
  gint32 nativo;
  gshort n, q;
  if (BIEN (r) || r == 100) { pon32 (o, -1); return; }
  d = g_malloc0 (2 * (6 + 1025));
  q = diagnostico ? ((Diagnostico) diagnostico) (tipo, h, 1, d, &nativo, d + 6, 1024, &n) : -1;
  if (BIEN (q)) { d[5] = ' '; bloque (o, (guint8 *) d, -1, 2, 2 * 1030, FALSE); }
  else pon32 (o, 0);
  g_free (d);
}

static void al_entrar (Llamada * x, gint f, gboolean w) {
  gpointer h = x->a[0], * a = x->a;
  Sentencia * s;
  GArray * o;
  guint i;
  if (f == GETDATA || f == FETCH || f == FETCHSCROLL || f == EXTENDEDFETCH) return;
  if (f < VISIBLES) {
    o = x->nota = g_array_sized_new (FALSE, FALSE, 1, 256);
    cabecera (o, E_LLAMADA, f == ENDTRAN || f == TRANSACT ? a[1] : h);
    pon8 (o, f);
    pon8 (o, w);
    pon64 (o, x->t0);
    if (f == DRIVERCONNECT) { pon8 (o, 1); texto (o, a[2], CORTO (a[3]), w); }
    else if (f == BROWSECONNECT) { pon8 (o, 1); texto (o, a[1], CORTO (a[2]), w); }
    else if (f == CONNECT) { pon8 (o, 2); texto (o, a[1], CORTO (a[2]), w); texto (o, a[3], CORTO (a[4]), w); }
    else if (f == PREPARE || f == EXECDIRECT) { pon8 (o, 1); texto (o, a[1], ENTERO (a[2]), w); }
    else if (f >= TABLES && f <= PROCEDURES) {
      pon8 (o, 3);
      for (i = 1; i < 7; i += 2) texto (o, a[i], CORTO (a[i + 1]), w);
    }
    else if (f == ENDTRAN || f == TRANSACT) { pon8 (o, 1); pon32 (o, 2); pon16 (o, CORTO (a[2])); }
    else pon8 (o, 0);
  }
  g_mutex_lock (&cerrojo);
  if (f == EXECDIRECT || f == EXECUTE) {
    s = sentencia (h);
    pon16 (x->nota, s->params->len);
    for (i = 0; i < s->params->len; i++) {
      Bufer * b = &g_array_index (s->params, Bufer, i);
      pon16 (x->nota, b->num);
      pon8 (x->nota, b->es == 4);
      valor (x->nota, b->tipo, b->es == 4 ? NULL : b->p, b->tam, b->es == 4 ? NULL : b->ind, TRUE, TRUE);
    }
  } else if (f < VISIBLES) pon16 (x->nota, 0);
  if ((f >= EXECDIRECT && f <= PROCEDURES) || f == MORERESULTS || f == CLOSECURSOR) cerrar (h);
  if (f == BINDPARAMETER) {
    Bufer b;
    b.num = CORTO (a[1]); b.es = CORTO (a[2]); b.tipo = CORTO (a[3]); b.p = a[7]; b.tam = ENTERO (a[8]); b.ind = a[9];
    s = sentencia (h);
    if (s->params->len < MAX_PARAMETROS) enlazar (s->params, &b);
  } else if (f == SETSTMTATTR) {
    gint que = ENTERO (a[1]);
    if (que == 27 || que == 9) sentencia (h)->tam = ENTERO (a[2]);
    else if (que == 26) sentencia (h)->leidas = a[2];
    else if (que == 5) sentencia (h)->paso = ENTERO (a[2]);
  } else if (f == FREESTMT && (s = g_hash_table_lookup (sentencias, h)) != NULL) {
    gint que = CORTO (a[1]);
    if (que <= 1) cerrar (h);
    if (que == 1) olvidar (h);
    if (que == 2) g_array_set_size (s->cols, 0);
    if (que == 3) g_array_set_size (s->params, 0);
  } else if (f == FREEHANDLE && CORTO (h) == 3) { cerrar (a[1]); olvidar (a[1]); }
  g_mutex_unlock (&cerrojo);
}

static void al_salir (Llamada * x, gint f, gboolean w, gint r) {
  gpointer h = x->a[0], * a = x->a;
  Sentencia * s;
  GArray * o = x->nota;
  gint64 us = g_get_monotonic_time () - x->reloj;
  if (f < VISIBLES) {
    if (r != 2) {   /* 2: sigue en marcha (asíncrona) */
      pon64 (o, us);
      pon16 (o, r);
      if (r == 99) pon32 (o, -1);
      else if (f == ENDTRAN) anotar_error (o, r, CORTO (h), a[1]);
      else if (f == TRANSACT) anotar_error (o, r, 2, a[1]);
      else anotar_error (o, r, f <= DISCONNECT ? 2 : 3, h);
      g_mutex_lock (&cerrojo);
      if (r == 99) sentencia (h)->espera = TRUE;
      if (cabe ()) pon (cola, o->data, o->len);
      g_mutex_unlock (&cerrojo);
    }
    g_array_free (o, TRUE);
    return;
  }
  o = NULL;
  if (r == -1 && f <= EXTENDEDFETCH) {
    o = g_array_new (FALSE, FALSE, 1);
    cabecera (o, E_ERROR_FETCH, h); pon64 (o, x->t0); pon64 (o, us); anotar_error (o, r, 3, h);
  } else if (f == PARAMDATA && r != 99) {
    o = g_array_new (FALSE, FALSE, 1);
    cabecera (o, E_FIN_ESPERA, h); pon64 (o, g_get_real_time ()); pon16 (o, r); anotar_error (o, r, 3, h);
  }
  g_mutex_lock (&cerrojo);
  if (f <= EXTENDEDFETCH) {
    s = sentencia (h);
    if (f == EXTENDEDFETCH && BIEN (r) && a[3] != NULL) s->leidas = a[3];
    if (BIEN (r)) leer_fila (s, h);
    else if (r == 100) { s->vista = TRUE; total (s, h); }
    else if (o != NULL && cabe ()) pon (cola, o->data, o->len);
  } else if (f == PARAMDATA) {
    s = sentencia (h);
    if (o != NULL && s->espera) { s->espera = FALSE; if (cabe ()) pon (cola, o->data, o->len); }
  } else if (f == ALLOCHANDLE || f == ALLOCSTMT) {
    gpointer nuevo;
    if (BIEN (r) && (f == ALLOCSTMT || CORTO (h) == 3) && leer (a[f == ALLOCSTMT ? 1 : 2], &nuevo, sizeof (nuevo))) olvidar (nuevo);
  } else if (BIEN (r)) {
    gint c = CORTO (a[1]);
    gboolean vale = c > 0 && c <= MAX_COLUMNAS;
    if (f == GETDATA) {
      s = sentencia (h);
      if (vale && s->n > 0 && s->n <= MAX_FILAS && !s->sin_filas && cabe ()) {
        /* Un dato largo se pide a trozos: basta con los primeros. */
        if (s->col == c) s->trozos++; else { s->col = c; s->trozos = 0; }
        if (s->trozos <= MAX_TEXTO) {
          cabecera (cola, E_VALOR, h); pon16 (cola, c);
          valor (cola, CORTO (a[2]), a[3], ENTERO (a[4]), a[5], FALSE, FALSE);
        }
      }
    } else if (f == ROWCOUNT) {
      gssize n;
      if (!sentencia (h)->vista && leer (a[1], &n, sizeof (n)) && n >= 0 && cabe ()) { cabecera (cola, E_AFECTADAS, h); pon32 (cola, (gint) n); }
    } else if (f == BINDCOL && c > 0 && c <= MAX_COLUMNAS) {
      Bufer b;
      guint i;
      b.num = c; b.tipo = CORTO (a[2]); b.es = 0; b.p = a[3]; b.tam = ENTERO (a[4]); b.ind = a[5];
      s = sentencia (h);
      if (b.p != NULL) enlazar (s->cols, &b);
      else for (i = 0; i < s->cols->len; i++) if (g_array_index (s->cols, Bufer, i).num == c) { g_array_remove_index (s->cols, i); break; }
    } else if (vale && (f == DESCRIBECOL || ((f == COLATTRIBUTE || f == COLATTRIBUTES)
        && (CORTO (a[2]) == 1 || CORTO (a[2]) == 18 || CORTO (a[2]) == 1011)))) {
      gpointer p = a[f == DESCRIBECOL ? 2 : 3];   /* 1 y 1011 son el nombre y 18 la etiqueta: así los pide .NET */
      if (p != NULL && cabe ()) { cabecera (cola, E_NOMBRE, h); pon16 (cola, c); pon8 (cola, w); texto (cola, p, -1, w); }
    }
  }
  g_mutex_unlock (&cerrojo);
  if (o != NULL) g_array_free (o, TRUE);
}

/* El dato de cada función es su número por 2, más 1 si es la variante Unicode. */
void onEnter (GumInvocationContext * ic) {
  Llamada * x = GUM_IC_GET_INVOCATION_DATA (ic, Llamada);
  gint dato = ENTERO (gum_invocation_context_get_listener_function_data (ic)), f = dato >> 1, i;
  x->activa = gum_invocation_context_get_depth (ic) == 0;   /* el gestor de controladores se llama a sí mismo */
  if (!x->activa) return;
  for (i = 0; i < (f == BINDPARAMETER ? 10 : 7); i++) x->a[i] = gum_invocation_context_get_nth_argument (ic, i);
  x->nota = NULL;
  x->t0 = f <= EXTENDEDFETCH ? g_get_real_time () : 0;
  al_entrar (x, f, dato & 1);
  x->reloj = f <= EXTENDEDFETCH ? g_get_monotonic_time () : 0;
}

void onLeave (GumInvocationContext * ic) {
  Llamada * x = GUM_IC_GET_INVOCATION_DATA (ic, Llamada);
  gint dato = ENTERO (gum_invocation_context_get_listener_function_data (ic));
  if (x->activa) al_salir (x, dato >> 1, dato & 1, CORTO (gum_invocation_context_get_return_value (ic)));
}
