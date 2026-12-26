# Changelog

**English** · [Español](#cambios) · [Português](#alterações)

Changes in each version of TrazaViva, newest first.

## 1.7 (2026-12-26)

- **Filter panel**: the **Filter** button opens a panel below the log with only the lines that match the search, and it fills up live. The whole log stays above; clicking a line in the panel takes you to it.
- **Files of any size, with no limit**: up to 500 MB, files open in full. Larger ones open right away at the end, and the earlier part loads by itself as you scroll up. Line numbers are those of the whole file: TrazaViva counts them in the background.
- **Search the earlier part too**: in a very large file, a notice says which part has not been searched yet, and a button extends the search back to the start.
- **Less memory and less waiting**: a 1 GB log opens in a third of the time and with less memory than in 1.6, and closing a tab frees its memory.
- **Much fuller help with regular expressions**: two examples of each common type of data (dates, times, HTTP codes, emails, web and IP addresses, network packets, SQL queries and parameters…) and two of each type of expression TrazaViva supports. Each one shows in colour what it finds, and one click searches for it. The help window opens at once.
- **Complete guide to regular expressions in the manual**, from scratch, with ready-to-copy recipes and answers to the most common questions.
- **Fixed**: when you cleared the search, the log could look blank because the window was still scrolled to the right.
- **Fixed**: if you scrolled up with the mouse wheel, the button still said **Pause** and had to be clicked twice. It now changes to **Resume** and one click is enough.
- **Fixed**: in large files, the number of lines found kept flickering during the search. It now moves on calmly.
- **Loading window** (Windows): when you open the `.exe`, the logo and the version appear while it gets ready, and disappear as soon as the program opens.
- **Smoother switch between light and dark themes**: it no longer slows down after you have opened the help with regular expressions.
- README and manual updated.

## 1.6 (2026-12-26)

- **More refresh rates**: 0.25, 0.75, 2.5, 3.5 and 4.5 seconds are new. With the ones there already were, you can now choose automatic, 0.25, 0.5, 0.75 or 1 second, and from there up to 5 in steps of half a second. It still starts at 1 second. The list now opens upwards, inside the window.
- **Clearer notice for large files**: when a file is over 300 MB, the bar at the bottom now says that the last 300 MB and whatever arrives are shown. These files already worked the same way; the old notice was confusing.
- README and manual updated.

## 1.5 (2026-12-25)

- **New Linux version**, just for following logs: tabs, search, colour rules and refresh as on Windows, without the ODBC part. It comes as an AppImage, a single file that opens without installing anything, and as a `.tar.gz` with an installer that needs no administrator permissions.
- **Qt’s own texts** (the menus of the text boxes and the custom colour picker) now appear in Spanish and Portuguese too; in Portuguese, with Brazilian wording.
- **New Diagnostics window**: the switch and the log are now together, with buttons to show everything, information, warnings or errors, a search box, live following, and copy and save.
- **Diagnostics opens with `Ctrl+Shift+W`** only. The button with the logo is gone from the bar, so more tabs fit.
- **The version** is now shown in the title bar of the window.
- **The diagnostics log is fully translated**, including the warning and detail levels, which always came out in Spanish.
- The Windows version keeps everything it had, ODBC included.
- Manual and README updated, with a section on Linux.

## 1.0 (2026-12-23)

First public version.

- **Several files at once**, each in its own tab, with new lines appearing in real time.
- **Refresh rate for each file**, automatic or every 0.5 to 5 seconds, with a button to pause and resume.
- **Keeps reading** if the log is emptied or starts again under the same name, without locking out the program that writes it.
- **Search** with plain text or regular expressions, with help and examples.
- **Colour rules** that are remembered and apply to every tab.
- **Live ODBC tracking** of 32-bit and 64-bit applications: connections, queries, parameters, rows, times and errors. It marks slow and repeated queries and can save what it shows to a file.
- **Diagnostics**: the application's own log, off until you turn it on.
- **English, Spanish and Portuguese**, with light and dark themes.
- **User manual** in PDF in all three languages.

---

# Cambios

Cambios de cada versión de TrazaViva, de la más reciente a la más antigua.

## Versión 1.7 (26-12-2026)

- **Panel de filtro**: el botón **Filtro** abre debajo de la traza un panel solo con las líneas que cumplen la búsqueda, que se va llenando en vivo. La traza completa sigue arriba; al pulsar una línea del panel, salta a ella.
- **Ficheros de cualquier tamaño, sin límite**: hasta 500 MB se abren enteros. Los mayores se abren enseguida por el final, y lo anterior se carga solo al subir. Los números de línea son los del fichero completo: TrazaViva los cuenta en segundo plano.
- **Buscar también en lo anterior**: en un fichero muy grande, un aviso dice qué parte falta por buscar y un botón extiende la búsqueda hasta el principio.
- **Menos memoria y menos espera**: un log de 1 GB se abre en un tercio del tiempo y con menos memoria que en la 1.6, y al cerrar una pestaña se libera su memoria.
- **Ayuda de expresiones regulares mucho más completa**: dos ejemplos de cada dato habitual (fechas, horas, códigos HTTP, correos, direcciones web e IP, tramas de red, consultas y parámetros de SQL…) y dos de cada tipo de expresión que admite TrazaViva. Cada uno enseña en color lo que encuentra y se busca con un clic. La ventana de ayuda se abre al momento.
- **Guía completa de expresiones regulares en el manual**, desde cero, con recetas listas para copiar y respuestas a las dudas más comunes.
- **Arreglado**: al borrar la búsqueda, la traza podía quedarse en blanco porque la ventana seguía desplazada a la derecha.
- **Arreglado**: si subías con la rueda del ratón, el botón seguía diciendo **Pausar** y había que pulsarlo dos veces. Ahora cambia a **Continuar** y basta con un clic.
- **Arreglado**: en los ficheros grandes, el recuento de líneas encontradas cambiaba sin parar mientras buscaba. Ahora avanza con calma.
- **Ventana de carga** (Windows): al abrir el `.exe` se ven el logo y la versión mientras se prepara, y desaparecen en cuanto se abre el programa.
- **Cambio entre tema claro y oscuro más suave**: ya no se ralentiza después de haber abierto la ayuda de expresiones regulares.
- README y manual actualizados.

## Versión 1.6 (26-12-2026)

- **Más tiempos de refresco**: son nuevos 0,25, 0,75, 2,5, 3,5 y 4,5 segundos. Con los que ya había, puedes elegir automático, 0,25, 0,5, 0,75 o 1 segundo, y desde ahí hasta 5 de medio en medio segundo. Sigue empezando en 1 segundo. La lista se abre ahora hacia arriba, dentro de la ventana.
- **Aviso más claro con los ficheros grandes**: cuando un fichero pasa de 300 MB, el pie de la ventana dice ahora que se muestran los últimos 300 MB y lo que vaya llegando. Estos ficheros ya funcionaban igual; el aviso anterior se prestaba a confusión.
- README y manual actualizados.

## Versión 1.5 (25-12-2026)

- **Nueva versión para Linux**, solo para seguir logs: pestañas, búsqueda, reglas de color y refresco como en Windows, sin la parte de ODBC. Viene como AppImage, un solo fichero que se abre sin instalar nada, y como `.tar.gz` con un instalador que no necesita permisos de administrador.
- **Los textos propios de Qt** (los menús de los campos de texto y el selector de color personalizado) salen ahora también en español y portugués; en portugués, con las palabras de Brasil.
- **Nueva ventana de Diagnóstico**: el interruptor y el log están ahora juntos, con botones para ver todo, información, avisos o errores, buscador, seguimiento en directo, y copiar y guardar.
- **Diagnóstico se abre solo con `Ctrl+Mayús+W`**. El botón con el logo ya no está en la barra, así que caben más pestañas.
- **La versión** se ve ahora en la barra de título de la ventana.
- **El log de diagnóstico está traducido del todo**, incluidos los niveles de aviso y detalle, que salían siempre en español.
- La versión de Windows conserva todo lo que tenía, ODBC incluido.
- Manual y README actualizados, con un apartado sobre Linux.

## Versión 1.0 (23-12-2026)

Primera versión pública.

- **Varios ficheros a la vez**, cada uno en su pestaña, con las líneas nuevas en tiempo real.
- **Refresco a elegir en cada fichero**, automático o entre 0,5 y 5 segundos, con un botón para pausar y continuar.
- **Sigue leyendo** si el log se vacía o empieza de nuevo con el mismo nombre, sin bloquear al programa que lo escribe.
- **Búsqueda** con texto normal o expresiones regulares, con ayuda y ejemplos.
- **Reglas de color** que se recuerdan y valen para todas las pestañas.
- **Seguimiento de ODBC en vivo** en aplicaciones de 32 y de 64 bits: conexiones, consultas, parámetros, filas, tiempos y errores. Marca las consultas lentas y las repetidas, y permite guardar en un fichero lo que muestra.
- **Diagnóstico**: el registro de la propia aplicación, apagado hasta que lo activas.
- **Español, inglés y portugués**, con tema claro y oscuro.
- **Manual de usuario** en PDF en los tres idiomas.

---

# Alterações

Alterações de cada versão do TrazaViva, da mais recente para a mais antiga.

## Versão 1.7 (26-12-2026)

- **Painel de filtro**: o botão **Filtro** abre por baixo do log um painel só com as linhas que correspondem à procura, que se vai enchendo em direto. O log completo continua em cima; ao clicar numa linha do painel, salta para ela.
- **Ficheiros de qualquer tamanho, sem limite**: até 500 MB abrem-se por inteiro. Os maiores abrem-se logo pelo fim, e o que está antes carrega-se sozinho ao subir. Os números de linha são os do ficheiro completo: o TrazaViva conta-os em segundo plano.
- **Procurar também no que está antes**: num ficheiro muito grande, um aviso diz que parte falta procurar e um botão estende a procura até ao princípio.
- **Menos memória e menos espera**: um log de 1 GB abre num terço do tempo e com menos memória do que na 1.6, e ao fechar um separador liberta-se a sua memória.
- **Ajuda de expressões regulares muito mais completa**: dois exemplos de cada dado habitual (datas, horas, códigos HTTP, e-mails, endereços web e IP, tramas de rede, consultas e parâmetros de SQL…) e dois de cada tipo de expressão que o TrazaViva admite. Cada um mostra a cores o que encontra e procura-se com um clique. A janela de ajuda abre de imediato.
- **Guia completo de expressões regulares no manual**, do início, com receitas prontas a copiar e respostas às dúvidas mais comuns.
- **Corrigido**: ao apagar a procura, o log podia ficar em branco porque a janela continuava deslocada para a direita.
- **Corrigido**: se subisse com a roda do rato, o botão continuava a dizer **Pausar** e era preciso clicar duas vezes. Agora muda para **Continuar** e basta um clique.
- **Corrigido**: nos ficheiros grandes, a contagem de linhas encontradas mudava sem parar durante a procura. Agora avança com calma.
- **Janela de arranque** (Windows): ao abrir o `.exe` veem-se o logótipo e a versão enquanto se prepara, e desaparecem assim que o programa abre.
- **Mudança mais suave entre tema claro e escuro**: já não fica mais lenta depois de abrir a ajuda de expressões regulares.
- README e manual atualizados.

## Versão 1.6 (26-12-2026)

- **Mais tempos de atualização**: são novos 0,25, 0,75, 2,5, 3,5 e 4,5 segundos. Com os que já havia, pode escolher automática, 0,25, 0,5, 0,75 ou 1 segundo, e daí até 5 de meio em meio segundo. Continua a começar em 1 segundo. A lista abre-se agora para cima, dentro da janela.
- **Aviso mais claro com os ficheiros grandes**: quando um ficheiro passa de 300 MB, o rodapé da janela diz agora que se mostram os últimos 300 MB e o que for chegando. Estes ficheiros já funcionavam da mesma forma; o aviso anterior prestava-se a confusão.
- README e manual atualizados.

## Versão 1.5 (25-12-2026)

- **Nova versão para Linux**, só para seguir logs: separadores, procura, regras de cor e atualização como em Windows, sem a parte de ODBC. Vem como AppImage, um único ficheiro que se abre sem instalar nada, e como `.tar.gz` com um instalador que não precisa de permissões de administrador.
- **Os textos próprios do Qt** (os menus das caixas de texto e o seletor de cor personalizada) aparecem agora também em espanhol e português; em português, com as palavras do Brasil.
- **Nova janela de Diagnóstico**: o interruptor e o log estão agora juntos, com botões para ver tudo, informação, avisos ou erros, caixa de procura, seguimento em direto, e copiar e guardar.
- **O Diagnóstico abre-se só com `Ctrl+Shift+W`**. O botão com o logótipo já não está na barra, por isso cabem mais separadores.
- **A versão** vê-se agora na barra de título da janela.
- **O log de diagnóstico está totalmente traduzido**, incluindo os níveis de aviso e detalhe, que saíam sempre em espanhol.
- A versão de Windows conserva tudo o que tinha, ODBC incluído.
- Manual e README atualizados, com uma secção sobre Linux.

## Versão 1.0 (23-12-2026)

Primeira versão pública.

- **Vários ficheiros ao mesmo tempo**, cada um no seu separador, com as linhas novas em tempo real.
- **Atualização à escolha em cada ficheiro**, automática ou entre 0,5 e 5 segundos, com um botão para pausar e continuar.
- **Continua a ler** se o log for esvaziado ou recomeçar com o mesmo nome, sem bloquear o programa que o escreve.
- **Procura** com texto normal ou expressões regulares, com ajuda e exemplos.
- **Regras de cor** que são recordadas e valem para todos os separadores.
- **Seguimento de ODBC em direto** em aplicações de 32 e de 64 bits: ligações, consultas, parâmetros, linhas, tempos e erros. Marca as consultas lentas e as repetidas, e permite guardar num ficheiro o que mostra.
- **Diagnóstico**: o registo da própria aplicação, desligado até o ativar.
- **Português, espanhol e inglês**, com tema claro e escuro.
- **Manual do utilizador** em PDF nos três idiomas.
