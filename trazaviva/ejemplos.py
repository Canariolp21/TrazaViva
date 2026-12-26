"""Ejemplos de expresiones regulares: los enseña la ayuda de la aplicación y de aquí salen también los del manual.

Cada ejemplo es (expresión, qué encuentra, un texto en el que coincide, otro en el que no).
"""
import sys

# (tipo de dato, sin forma propia, ejemplos)
HABITUALES = [
    ("Palabras", "", [
        ("error|warn", "Líneas con «error» o con «warn»", "WARN slow reply", "INFO all good"),
        ("^(?=.*error)(?=.*order).+", "Líneas con «error» y «order», en cualquier orden", "order 7: error 500", "order 7: done")]),
    ("Descartar líneas", "", [
        ("^(?!.*debug).+", "Líneas que no contienen «debug»", "INFO started", "DEBUG started"),
        ("^(?!.*(debug|trace)).+", "Líneas que no contienen «debug» ni «trace»", "INFO started", "TRACE started")]),
    ("Fechas", "", [
        (r"\b\d{4}-\d\d-\d\d\b", "Fechas como 2026-12-26", "on 2026-12-26", "on 26/12/2026"),
        (r"\b\d\d?/\d\d?/\d{4}\b", "Fechas como 26/12/2026", "on 26/12/2026", "on 2026-12-26")]),
    ("Horas", "", [
        (r"\b1[0-4]:\d\d:\d\d", "Horas entre las 10:00 y las 14:59", "at 12:30:05", "at 09:30:05"),
        (r"\b09:3[0-4]:", "De las 09:30:00 a las 09:34:59", "09:32:10 INFO", "09:35:10 INFO")]),
    ("Tiempos de respuesta", "", [
        (r"\d{4,} ms", "Tiempos de 1.000 ms o más", "done in 1840 ms", "done in 35 ms"),
        (r"\b([5-9]\d\d|\d{4,}) ms\b", "Tiempos de 500 ms o más", "in 640 ms", "in 240 ms")]),
    ("Códigos HTTP", "", [
        (r"\b[45]\d\d\b", "Errores, del 400 al 599", "GET /orders 404", "GET /orders 200"),
        (r"\b5\d\d\b", "Solo errores del servidor, del 500 al 599", "GET /orders 503", "GET /orders 404")]),
    ("Correos", "", [
        (r"[\w.+-]+@[\w-]+\.[\w.-]+", "Cualquier correo electrónico", "sent to ana@example.com", "sent to ana"),
        (r"[\w.+-]+@example\.com\b", "Solo los correos de «example.com»", "sent to ana@example.com", "sent to ana@example.org")]),
    ("Direcciones web", "", [
        (r"https?://\S+", "Cualquier dirección web", "see https://example.com/a", "see example.com"),
        (r"[?&]id=\d+", "El parámetro «id» de una dirección, con su número", "GET /orders?id=4021", "GET /orders?page=2")]),
    ("Direcciones IP", "", [
        (r"\b\d{1,3}(\.\d{1,3}){3}\b", "Cualquier dirección IP de cuatro números", "from 192.168.1.20", "version 1.20"),
        (r"\b10\.0\.\d{1,3}\.\d{1,3}\b", "Direcciones de la red 10.0.x.x", "from 10.0.3.17", "from 10.1.3.17")]),
    ("Direcciones MAC y puertos", "", [
        (r"\b([0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", "Direcciones MAC, con dos puntos o guiones", "src 00:1a:2b:3c:4d:5e", "src 00:1a:2b"),
        (r"\b\d{1,3}(\.\d{1,3}){3}[:.]443\b", "Una IP con el puerto 443, como 10.0.3.17:443", "to 10.0.3.17:443", "to 10.0.3.17:8080")]),
    ("Tramas de red", "", [
        (r"\b([0-9a-f]{2} ){3,}[0-9a-f]{2}\b", "Bytes en hexadecimal: cuatro o más, separados por un espacio", "rx 02 41 42 43 03", "rx 02 41"),
        (r"Flags \[[SR]", "Conexiones TCP que se abren (S) o se cortan (R), en tcpdump", "to 10.0.3.20.443: Flags [S]", "to 10.0.3.20.443: Flags [P.]")]),
    ("Consultas SQL", "", [
        (r"\b(select|insert|update|delete)\b.*\borders\b", "Consultas sobre la tabla «orders»", "SELECT id FROM orders", "SELECT id FROM users"),
        (r"^(?=.*\b(update|delete)\b)(?!.*\bwhere\b).+", "«UPDATE» o «DELETE» sin «WHERE» en la línea", "DELETE FROM orders", "DELETE FROM orders WHERE id = 7")]),
    ("Parámetros de SQL", "", [
        (r"(?<![\w@])@\w+ *= *('[^']*'|[^\s,;)]+)", "Un parámetro con su valor, como @id = 4021", "EXEC find @id = 4021, @city = 'Vigo'", "EXEC find 4021, 'Vigo'"),
        (r"(?<![\w:]):[a-z]\w*", "Parámetros con nombre, como «:id»", "WHERE id = :id AND city = :city", "WHERE id = 4021 at 09:31:02")]),
    ("Rutas de ficheros", "", [
        (r"\b[A-Z]:\\\S+", "Rutas de Windows sin espacios", r"open C:\Logs\app.log", "open /var/log/app.log"),
        (r"(?<!\S)/[\w.-]+(/[\w.-]+)+", "Rutas de Linux sin espacios", "open /var/log/app.log", r"open C:\Logs\app.log")]),
    ("Números e identificadores", "", [
        (r"\b\d+(\.\d+)?%", "Porcentajes, con decimales o sin ellos", "disk 85.5%", "disk 85 GB"),
        (r"\b[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", "Identificadores UUID", "id 1b4e28ba-2fa1-11d2-883f-0016d3cca427", "id 1b4e28ba-2fa1")]),
    ("Errores de programas", "", [
        (r"\b\w+Exception\b", "Nombres de excepciones", "java.io.IOException: closed", "no exceptions here"),
        (r"^\s+at ", "Líneas de la traza de una excepción de Java", "    at com.shop.Orders.save", "started at 09:31")]),
]

# (título, cómo se escribe, ejemplos)
TIPOS = [
    ("Texto tal cual", "abc", [
        ("timeout", "La palabra «timeout», también dentro de otra", "gateway timeout", "gateway ready"),
        ("order 40", "«order 40» seguido de lo que sea", "order 4021 created", "order 5021 created")]),
    ("Un carácter cualquiera", ".", [
        ("thread-.", "«thread-» y un carácter más", "thread-7 ready", "last thread-"),
        ("5.. in", "Un 5, dos caracteres cualesquiera e « in»", "GET /a 503 in 12 ms", "GET /a 200 in 12 ms")]),
    ("Un símbolo tal cual", "\\", [
        (r"\.log", "Un punto de verdad y «log»", "open app.log", "open catalog"),
        (r"\(null\)", "«(null)», con sus paréntesis", "user=(null)", "user=null")]),
    ("Caracteres que no se ven o no están en el teclado", r"\t  \xhh  \uhhhh", [
        (r"\t", "Un tabulador", "id\tname", "id name"),
        (r"\u20ac", "El símbolo del euro, por su código", "total 20 €", "total 20 $")]),
    ("Uno de varios caracteres", "[abc]", [
        ("thread-[135]", "«thread-1», «thread-3» o «thread-5»", "thread-3 ready", "thread-4 ready"),
        ("[<>=]", "Un signo de menor, mayor o igual", "id=7", "id 7")]),
    ("Un rango de caracteres", "[a-z]", [
        ("[a-f0-9]{8}", "Ocho cifras hexadecimales seguidas", "trace 9f3c01ab", "trace 9f3c"),
        ("server[1-4]", "De «server1» a «server4»", "server2 ready", "server7 ready")]),
    ("Cualquier carácter menos esos", "[^abc]", [
        ('"[^"]+"', "Un texto entre comillas", 'name="Ana Ruiz"', "name=Ana"),
        ("status=[^0]", "«status=» con algo que no sea un cero", "status=3", "status=0")]),
    ("Cifras, letras y espacios", r"\d  \w  \s", [
        (r"\d\d:\d\d:\d\d", "Una hora como 09:31:02", "at 09:31:02", "at 9:31"),
        (r"user=\w+\s", "«user=», una palabra y un espacio", "user=ana logged in", "user= logged in")]),
    ("Lo que no es cifra, letra o espacio", r"\D  \W  \S", [
        (r"id=\D", "«id=» sin una cifra detrás", "id=none", "id=25"),
        (r"path=\S+", "«path=» y todo hasta el primer espacio", "path=/var/log/app.log ok", "path= ok")]),
    ("Una cosa u otra", "a|b", [
        ("timeout|refused", "Líneas con una de las dos palabras", "connection refused", "connection open"),
        ("^(INFO|DEBUG) ", "Líneas que empiezan por «INFO» o «DEBUG»", "INFO started", "ERROR in INFO")]),
    ("Cero o más veces", "*", [
        ("error.*timeout", "«error» y, más adelante en la línea, «timeout»", "ERROR payments timeout", "timeout, then error"),
        (r"id= *\d", "«id=» y una cifra, con espacios o sin ellos", "id=   25", "id=none")]),
    ("Una o más veces", "+", [
        (r"\d+ ms", "Un número y « ms»", "in 35 ms", "in ms"),
        (r"\s+$", "Espacios que sobran al final de la línea", "done   ", "done")]),
    ("Puede estar o no", "?", [
        ("https?:", "«http:» o «https:»", "http://example.com", "ftp://example.com"),
        ("orders? 40", "«order 40» u «orders 40»", "orders 40 and 41", "order: 40")]),
    ("Un número exacto de veces", "{n}  {n,}  {n,m}", [
        (r"\b\d{5}\b", "Un número de cinco cifras justas", "code 28013", "code 280131"),
        (r"\b\d{2,3} ms", "Tiempos de dos o tres cifras", "in 350 ms", "in 1350 ms")]),
    ("Lo menos posible", "*?  +?  ??  {n,m}?", [
        ("<.+?>", "Cada etiqueta por separado, no todas juntas", "<b>text</b>", "a < b"),
        ('".*?"', "Cada texto entre comillas por separado", 'from "a" to "b"', "from a to b")]),
]
if sys.version_info >= (3, 11):  # las versiones anteriores de Python no las entienden
    TIPOS.append(("Sin devolver nada de lo tomado", "*+  ++  ?+  {n,m}+  (?>…)", [
        (r"\d++(?! ms)", "Números enteros que no van seguidos de « ms»", "order 4021 done", "in 4021 ms"),
        (r"(?>\d+)(?!%)", "Números enteros que no van seguidos de «%»", "disk 85 GB", "disk 85%")]))
TIPOS += [
    ("Principio y final de la línea", "^  $", [
        ("^2026", "Líneas que empiezan por «2026»", "2026-12-26 INFO", "INFO 2026"),
        ("ms$", "Líneas que terminan en «ms»", "done in 35 ms", "35 ms total")]),
    ("Límite de palabra", r"\b  \B", [
        (r"\berror\b", "La palabra «error» sola, no «errors»", "an error here", "no errors"),
        (r"\Border", "«order» solo si va pegado a algo por delante", "preorder 7", "order 7")]),
    ("Grupos", "( )", [
        (r"(\d\d:){2}\d\d", "Dos cifras y dos puntos, dos veces, y dos cifras más", "at 09:31:02", "at 09:31"),
        (r"\b(GET|POST) /orders", "Una petición GET o POST a «/orders»", "POST /orders 201", "PUT /orders 200")]),
    ("Grupos que no se numeran", "(?:…)", [
        (r"(?:\w+\.){2}\w+", "Tres palabras unidas por puntos", "at com.shop.Orders", "at shop.Orders"),
        (r"(?:error|warn): (\w+) \1", "Tras «error:» o «warn:», una palabra repetida", "warn: retry retry", "warn: retry later")]),
    ("Lo mismo que ya salió", r"\1", [
        (r"\b(\w+) \1\b", "Una palabra repetida dos veces seguidas", "the the file", "the file"),
        (r"(\d)\1{3}", "La misma cifra cuatro veces seguidas", "code 7777", "code 7787")]),
    ("Grupos con nombre", "(?P<n>…)  (?P=n)", [
        (r"from=(?P<ip>\S+) to=(?P=ip)\b", "Origen y destino iguales", "from=10.0.0.1 to=10.0.0.1", "from=10.0.0.1 to=10.0.0.2"),
        (r"(?P<q>[\"']).+?(?P=q)", "Un texto entre comillas dobles o simples, sin mezclarlas", "name='Ana'", "name='Ana\"")]),
    ("Solo si detrás viene…", "(?=…)", [
        (r"\d+(?= ms)", "El número que va delante de « ms»", "GET 200 in 35 ms", "GET 200"),
        (r"order(?=.*failed)", "«order» si más adelante pone «failed»", "order 7 failed", "order 7 done")]),
    ("Solo si detrás no viene…", "(?!…)", [
        (r"error(?! 404)", "«error» si no le sigue « 404»", "error 500", "error 404"),
        (r"^(?!INFO).+", "Líneas que no empiezan por «INFO»", "ERROR disk", "INFO disk")]),
    ("Solo si delante está…", "(?<=…)", [
        (r"(?<=order )\d+", "El número que va detrás de «order »", "order 4021", "user 4021"),
        (r"(?<=user=)\w+", "El valor de «user=»", "user=ana", "name=ana")]),
    ("Solo si delante no está…", "(?<!…)", [
        (r"(?<!no )errors", "«errors» si no pone «no » delante", "3 errors", "no errors"),
        (r"(?<![\d-])\d{4}(?![\d-])", "Cuatro cifras sueltas, que no sean parte de una fecha", "order 4021", "2026-12-26")]),
    ("Según haya salido o no un grupo", "(?(1)…|…)", [
        (r"^(\()?\d+(?(1)\))$", "Un número solo, o entre paréntesis bien cerrados", "(25)", "(25"),
        (r'^(")?[^"]+(?(1)")$', "Una línea entera entre comillas, o sin ninguna", '"done"', '"done')]),
    ("Distinguir mayúsculas", "(?-i:…)", [
        ("(?-i:ERROR)", "«ERROR» en mayúsculas, no «error»", "ERROR disk", "no error"),
        (r"\b(?-i:[A-Z]{3,})\b", "Palabras de tres letras o más en mayúsculas", "Task FAILED", "Task failed")]),
    ("Solo letras sin tilde", "(?a:…)", [
        (r"\b(?a:\w+)$", "Líneas que acaban en una palabra sin tildes ni eñes", "user=Ana", "user=Íñ"),
        (r"^(?a:[\w ]+)$", "Líneas enteras solo con letras sin tilde, cifras y espacios", "job 7 done", "job 7 terminó")]),
    ("Comentarios y espacios de adorno", "(?#…)  (?x)", [
        (r"\b5\d\d\b(?#server errors)", "Números del 500 al 599; el comentario no cuenta", "GET /a 503", "GET /a 404"),
        (r"(?x) \d+ \s ms", "Lo mismo que «\\d+\\sms»: con (?x) los espacios no cuentan", "in 35 ms", "in 35ms")]),
]

PIEZAS = [(".", "Un carácter cualquiera"), (".*", "Cualquier texto, o nada"), (r"\d", "Una cifra"),
          (r"\w", "Una letra, una cifra o _"), (r"\s", "Un espacio o un tabulador"), (r"\S", "Cualquier carácter que no sea un espacio"),
          (r"\d+", "Un número de una o más cifras"), ("|", "Una cosa u otra"), ("[abc]", "Una de esas letras"),
          ("[^abc]", "Un carácter que no sea ninguno de esos"), ("[a-z]", "Una letra de la a la z"),
          ("*", "Lo anterior, cero o más veces"), ("+", "Lo anterior, una o más veces"),
          ("?", "Lo anterior puede no estar"), ("{3}", "Lo anterior, 3 veces seguidas"), ("{2,5}", "Lo anterior, de 2 a 5 veces"),
          ("^", "Principio de la línea"), ("$", "Final de la línea"), (r"\b", "Límite de palabra"),
          (r"\.", "Un punto tal cual (\\ anula el símbolo)"), ("()", "Un grupo"),
          ("(?=)", "Solo si detrás viene lo que pongas dentro"), ("(?!)", "Solo si detrás no viene lo que pongas dentro"),
          ("(?<=)", "Solo si delante está lo que pongas dentro"), ("(?<!)", "Solo si delante no está lo que pongas dentro"),
          ("(?-i:)", "Lo de dentro distingue mayúsculas")]
