<p align="center">
  <a href="README.md">English</a> · <a href="README.es.md">Español</a> · <b>Português</b>
</p>

<p align="center">
  <img src="docs/img/pt/banner.png" alt="TrazaViva: leitor de ficheiros em tempo real para Windows e Linux" width="100%">
</p>

<p align="center">
  <img alt="Windows de 64 bits" src="https://img.shields.io/badge/Windows-64%20bits-005FB8">
  <img alt="Linux de 64 bits" src="https://img.shields.io/badge/Linux-64%20bits-005FB8">
  <img alt="Python 3.10 a 3.14" src="https://img.shields.io/badge/Python-3.10%20a%203.14-3776AB?logo=python&logoColor=white">
  <img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-17714B">
  <img alt="100 % local" src="https://img.shields.io/badge/dados-100%25%20local-555">
</p>

<p align="center">
  <b>Veja os seus logs crescer em tempo real, cada um no seu separador, e encontre logo o que procura.</b><br>
  Em Windows, mostra também em direto o que uma aplicação faz por ODBC.
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇️ Transferir o TrazaViva para Windows ou Linux</b></a>
  &nbsp;·&nbsp; <a href="Manual_TrazaViva_PT.pdf"><b>📘 Manual do utilizador (PDF)</b></a>
  &nbsp;·&nbsp; <a href="#como-se-usa">Como se usa</a>
  &nbsp;·&nbsp; <a href="#seguimento-de-odbc">Seguimento de ODBC</a>
  &nbsp;·&nbsp; <a href="#perguntas-frequentes">Perguntas frequentes</a>
  &nbsp;·&nbsp; <a href="CHANGELOG.md#alterações">Alterações</a>
</p>

> [!WARNING]
> **Em Windows, o seguimento de ODBC pode fazer disparar o antivírus.** Usa o [Frida](https://frida.re), que alguns antivírus assinalam como suspeito. Leia [Seguimento de ODBC](#seguimento-de-odbc) antes de o usar, sobretudo num computador da empresa.

---

## Índice

- [O que é o TrazaViva?](#o-que-é-o-trazaviva)
- [Capturas de ecrã](#capturas-de-ecrã)
- [O que pode fazer](#o-que-pode-fazer)
- [Como se usa](#como-se-usa)
- [Seguimento de ODBC](#seguimento-de-odbc)
- [Privacidade](#privacidade)
- [Limitações](#limitações)
- [Perguntas frequentes](#perguntas-frequentes)
- [Para programadores](#para-programadores)
- [Créditos e componentes de terceiros](#créditos-e-componentes-de-terceiros)
- [Licença](#licença)

## O que é o TrazaViva?

Um programa de secretária para ver ficheiros de texto que outro programa está a escrever, como os logs. Abre os que quiser, cada um no seu separador, e as linhas novas aparecem sozinhas. Pode procurar neles, realçar com cores o que lhe interessa e pausar quando quiser ler com calma.

## Capturas de ecrã

<p align="center">
  <img src="docs/img/pt/01_principal.png" alt="Um log aberto com uma procura e três regras de cor" width="85%">
  <br><sub>Um log em direto, com uma procura a amarelo e três regras de cor.</sub>
</p>

<p align="center">
  <img src="docs/img/pt/08_filtro.png" alt="Painel de filtro por baixo do log" width="85%">
  <br><sub><b>Filtro:</b> em cima, o log completo; em baixo, só as linhas que procura.</sub>
</p>

<table>
  <tr>
    <td width="50%"><img src="docs/img/pt/02_odbc.png" alt="Seguimento de ODBC"><br><sub><b>ODBC em direto:</b> cada consulta com o seu tempo, os seus parâmetros e as suas linhas. Marca as lentas e as repetidas.</sub></td>
    <td width="50%"><img src="docs/img/pt/05_oscuro.png" alt="Tema escuro"><br><sub><b>Tema escuro:</b> muda-se com um clique.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/img/pt/03_reglas.png" alt="Janela de regras de cor"><br><sub><b>Regras de cor:</b> cada texto com a sua cor, só a palavra ou toda a linha.</sub></td>
    <td><img src="docs/img/pt/04_odbc_lista.png" alt="Lista de aplicações que usam ODBC"><br><sub><b>Escolher aplicação:</b> as que usam ODBC nesse momento, de 32 e de 64 bits.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/pt/07_linux.png" alt="O TrazaViva em Linux, sem o botão ODBC" width="85%">
  <br><sub><b>Em Linux:</b> a mesma janela, sem a parte de ODBC.</sub>
</p>

<sub>Os dados das capturas são inventados.</sub>

## O que pode fazer

- **Vários ficheiros em separadores.** Se chegarem linhas a um separador que não está a ver, diz-lhe quantas.
- **Atualização à sua medida** em cada ficheiro: automática ou entre 0,25 e 5 segundos. E um botão para pausar e continuar.
- **Aguenta as mudanças de ficheiro.** Se o log for esvaziado ou recomeçar com o mesmo nome, continua a ler, sem bloquear o programa que o escreve.
- **Procura** com texto normal ou expressões regulares, sem distinguir maiúsculas. Traz uma [ajuda com exemplos](docs/img/pt/06_expresiones.png) de datas, e-mails, códigos HTTP, tramas de rede, SQL e muito mais, que se aplicam com um clique. O [manual](Manual_TrazaViva_PT.pdf) explica-as todas.
- **Painel de filtro** por baixo do log, só com as linhas que correspondem à procura e em direto.
- **Regras de cor** que são recordadas e valem para todos os separadores, com a contagem de cada uma.
- **ODBC em direto (só em Windows):** ligações, consultas, parâmetros, linhas, tempos e erros.
- **Ficheiros de qualquer tamanho.** Os muito grandes abrem-se logo pelo fim, e o que está antes carrega-se ao subir, com os seus números de linha reais.
- **Leve.** Guarda as linhas comprimidas em memória.
- **Português, espanhol e inglês**, com tema claro e escuro.

## Como se usa

> 📘 Prefere um guia completo com imagens? Está tudo no [**manual do utilizador (PDF)**](Manual_TrazaViva_PT.pdf).

### Windows: o programa já pronto (recomendado)

1. Transfira `TrazaViva.exe` a partir de [Releases](../../releases/latest).
2. Faça duplo clique. Não é preciso instalar mais nada.
3. Arraste os seus ficheiros para a janela ou clique em **Abrir**.

> O Windows pode avisar com «O Windows protegeu o seu PC» porque o programa não está assinado. Clique em **Mais informações → Executar mesmo assim**.

### Linux: o programa já pronto (recomendado)

1. Transfira `TrazaViva-1.7-x86_64.AppImage` a partir de [Releases](../../releases/latest).
2. Dê-lhe permissão de execução e abra-o:
   ```sh
   chmod +x TrazaViva-1.7-x86_64.AppImage
   ./TrazaViva-1.7-x86_64.AppImage
   ```

É um único ficheiro e não precisa de instalação. Também pode dar-lhe a permissão em **Propriedades → Permissões** e abri-lo com duplo clique. Se indicar que falta o FUSE, instale o pacote `fuse3` ou abra-o com `--appimage-extract-and-run`.

**Para o ter no menu de aplicações**, transfira antes `TrazaViva-1.7-linux-x86_64.tar.gz` e instale-o no seu utilizador, sem `sudo`:

```sh
tar xzf TrazaViva-1.7-linux-x86_64.tar.gz
cd TrazaViva-1.7-linux-x86_64
./instalar.sh
```

Para o remover: `./instalar.sh --quitar`. A versão de Linux serve para seguir ficheiros; não inclui ODBC nem o Frida.

### A partir do código (com Python)

1. Instale o [Python](https://www.python.org/downloads/) de 64 bits, de 3.10 a 3.14 (a variante 3.14t não serve).
2. Transfira o projeto (botão verde **Code → Download ZIP**) e descomprima-o.
3. Em Windows, duplo clique em **`generar_exe.bat`**. Prepara tudo e deixa o programa em `dist\TrazaViva.exe`.
4. Em Linux, execute **`sh generar_linux.sh`**. Deixa o programa, o seu `.tar.gz` e o seu `.AppImage` em `dist/`.
5. Depois, **`ejecutar.bat`** ou **`sh ejecutar.sh`** abre o TrazaViva diretamente a partir do código.

### Atalhos de teclado

| Atalho | O que faz |
|---|---|
| `Ctrl+O` | Abrir ficheiros |
| `Ctrl+F` | Ir para a caixa de procura |
| `Enter` / `Shift+Enter` (na caixa de procura) ou `F3` / `Shift+F3` | Correspondência seguinte / anterior |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Separador seguinte / anterior |
| `Ctrl+W` | Fechar o separador |
| `Ctrl+S` | Guardar num ficheiro o que um separador ODBC mostra (só em Windows) |
| `Ctrl+Shift+W` | Abrir o **Diagnóstico**, o registo de erros da própria aplicação (só com o teclado, não há botão) |

## Seguimento de ODBC

*Só na versão de Windows.*

Clique em **ODBC**, escolha uma aplicação (ou todas) e verá num separador o que ela faz a partir desse momento. Com um clique numa linha aparece o SQL completo, os seus parâmetros, as primeiras 100 linhas ou o erro.

**Antes de o usar, tenha em conta que:**

- **O antivírus pode dar um alerta.** Para ver as chamadas, o TrazaViva liga-se à outra aplicação com o [Frida](https://frida.re), uma ferramenta de análise de software. Num computador da empresa, peça antes autorização ao departamento de informática.
- **Pode chegar a fechar a aplicação seguida.** Não a modifica no disco, mas guarde antes o que tiver a meio.
- **Se a aplicação foi aberta como administrador**, o TrazaViva também tem de ser aberto assim.
- **As consultas podem conter dados pessoais.** Use-o só com aplicações que tenha autorização para analisar e reveja o que guardar antes de o partilhar.

Para experimentar sem risco, `ejemplo_odbc.bat` abre uma aplicação inventada de 32 bits que faz consultas a um ficheiro de exemplo.

Se só quiser ler ficheiros, não clique em **ODBC**: o TrazaViva não se liga a nada até que escolha uma aplicação.

## Privacidade

- Tudo acontece **no seu PC**. O TrazaViva não tem servidores nem envia dados para lado nenhum.
- Só lê os seus ficheiros; nunca escreve neles.
- As palavras-passe das cadeias de ligação ODBC ficam ocultas.
- Recorda as suas preferências e regras de cor em `%APPDATA%\TrazaViva\ajustes.json` (em Linux, `~/.config/TrazaViva/ajustes.json`).
- O registo de diagnóstico está desligado até o ativar. Não guarda o conteúdo dos seus ficheiros nem o que procura, mas guarda nomes de pastas e ficheiros.

## Limitações

- Para **Windows de 64 bits** (testado no Windows 11) e **Linux x86_64** com ambiente de trabalho e glibc 2.34 ou posterior (testado em Ubuntu 22.04 e 24.04).
- O seguimento de ODBC só existe em Windows.
- Abre ficheiros de qualquer tamanho. Até 500 MB abrem-se por inteiro; os maiores, pelo fim, e o que está antes carrega-se sozinho ao subir. A procura abrange o que está carregado: um aviso di-lo, e **Procurar também no que está antes** estende-a a todo o ficheiro, o que ocupa mais memória. O seu ficheiro não é modificado.
- Lê texto em UTF-8, UTF-16 (com a sua marca inicial) e Windows-1252.
- Em ODBC só se vê o que acontece depois de se ligar, não o anterior.

## Perguntas frequentes

<details>
<summary><b>O meu antivírus avisa ao abrir ou ao usar ODBC</b></summary>

O programa não está assinado e inclui o Frida, que alguns antivírus assinalam porque também pode ser usado com más intenções. O código está aqui para que qualquer pessoa o reveja, e com `generar_exe.bat` pode criar o seu próprio `.exe`. Num computador da empresa, não o desbloqueie por sua conta: consulte o departamento de informática.
</details>

<details>
<summary><b>A minha aplicação não aparece na lista de ODBC</b></summary>

Tem de estar aberta e já ter usado ODBC. Clique em «Atualizar lista». Se continuar sem aparecer, feche o TrazaViva e abra-o como administrador.
</details>

<details>
<summary><b>O TrazaViva falha ou comporta-se de forma estranha</b></summary>

Prima `Ctrl+Shift+W` com a janela do TrazaViva à frente: abre-se o **Diagnóstico**. Não tem botão, por isso é a única forma de entrar. Ative o interruptor, repita o que provoca o problema e consulte o log nessa mesma janela. Desative-o quando terminar.
</details>

<details>
<summary><b>Em Linux, um log de <code>/var/log</code> indica «Permission denied»</b></summary>

O seu utilizador não o pode ler. Em Ubuntu e Debian costuma bastar `sudo usermod -aG adm $USER` e iniciar sessão de novo. Não abra o TrazaViva como root.
</details>

<details>
<summary><b>O log deixou de estar disponível</b></summary>

O TrazaViva continua a tentar e retoma sozinho assim que o ficheiro voltar a aparecer com o mesmo nome.
</details>

<details>
<summary><b>Procuro um texto com símbolos e não o encontra</b></summary>

As expressões regulares estão ativadas no início, e nelas símbolos como `.`, `(` ou `?` têm um significado especial. Desative o botão **`.*`** para procurar o texto tal e qual.
</details>

## Para programadores

Feito em **Python + PySide6**. O seguimento de ODBC usa o **Frida**, com um agente em C. Os nomes dos ficheiros e os comentários do código estão em espanhol.

| Ficheiro | Para que serve |
|---|---|
| `generar_exe.bat` | Prepara o ambiente se faltar e cria `dist\TrazaViva.exe`. Com `carpeta` cria uma pasta em vez de um único ficheiro |
| `generar_linux.sh` | O mesmo em Linux: cria `dist/TrazaViva`, o seu `.tar.gz` e o seu `.AppImage` |
| `ejecutar.bat`, `ejecutar.sh` | Abrem o TrazaViva sem criar o executável |
| `ejemplo_odbc.bat` | Abre a aplicação de exemplo que usa ODBC |
| `probar_odbc.bat` | Teste mínimo de ODBC na consola |

Testes: `.venv\Scripts\python -m unittest discover pruebas` (em Linux, `.venv/bin/python`)

**Estrutura:**

```
main.py                        arranque
trazaviva/
  ventana.py, vista.py,
  dialogos.py, estilo.py       interface
  lector.py, documento.py      leitura em direto e procura
  odbc.py, llamadas.py         seguimento de ODBC
  ajustes.py, registro.py,
  textos.py                    preferências, log próprio e idiomas
  ejemplos.py                  exemplos da ajuda de expressões regulares
recursos/
  agente.js, agente.c          o que se carrega na aplicação seguida
  textos.json                  traduções
exe.spec, version_exe.txt      receita do executável e propriedades do .exe
imagen_carga.py                desenho da janela de arranque (Windows)
instalador_linux/              instalador e LEEME (leia-me) da versão de Linux
pruebas/                       testes automáticos
ejemplo/                       aplicação inventada para experimentar ODBC
README.pt.md                   este ficheiro (português)
README.md, README.es.md        o mesmo em inglês e em espanhol
Manual_TrazaViva_PT.pdf        manual do utilizador em português
Manual_TrazaViva_EN.pdf        manual em inglês
Manual_TrazaViva.pdf           manual em espanhol
CHANGELOG.md                   alterações de cada versão
licenses/                      textos de licença de terceiros
docs/img/                      imagens dos README
```

Não publique logs nem consultas reais. O `.gitignore` já exclui `log/`, `capturas/`, os `.log` e os `odbc-*.txt`.

## Créditos e componentes de terceiros

O TrazaViva apoia-se nestes projetos livres. Obrigado aos seus autores!

| Componente | Para quê | Licença |
|---|---|---|
| [Python](https://www.python.org/) | linguagem | PSF |
| [PySide6 / Qt](https://doc.qt.io/qtforpython-6/) | interface | LGPL-3.0 |
| [Frida](https://frida.re) | seguimento de ODBC (só Windows) | wxWindows 3.1 |
| [PyInstaller](https://pyinstaller.org/) | criar os executáveis | GPL-2.0 com exceção |
| [Tcl/Tk](https://www.tcl-lang.org/) | janela de arranque do `.exe` de Windows | Tcl/Tk |

Pormenores de cada licença em [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) (em inglês).

## Licença

O código do TrazaViva é publicado com licença **MIT** (ver [LICENSE](LICENSE)): pode usá-lo, copiá-lo e modificá-lo livremente, citando o autor.
Os componentes de terceiros mantêm as suas próprias licenças.
