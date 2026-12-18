[English](README.md) | Español

# orca-roblox-learning-mcp

Servidor [Model Context Protocol](https://modelcontextprotocol.io) de solo lectura que expone un corpus de aprendizaje local sobre Orca y Roblox Studio a cualquier cliente MCP (Claude, OpenCode, Orca y otros). Los agentes pueden buscar tutoriales, leer chuletas y abrir notas de investigación sin acceso a red ni permisos de escritura.

> **Repo de documentación.** Publica el código del servidor y su configuración. El corpus en sí (tutoriales en Markdown, chuletas, notas de investigación) es material propio y se queda privado; el servidor lo lee del directorio que le indiques.

## Por qué

Llevo notas en Markdown sobre dos herramientas que uso a diario. Los agentes trabajan mejor cuando pueden consultar esas notas en vez de adivinar o cargar ficheros enteros en el contexto. Este servidor les da una interfaz de lectura estrecha y segura:

- Superficie pequeña: seis herramientas de solo lectura.
- Los resultados se limitan con `max_chars` y `limit`, así que una búsqueda nunca llena la ventana de contexto.
- Los mensajes de error indican cómo corregir el problema (por ejemplo, qué variable de entorno definir).

## Arquitectura

```mermaid
flowchart LR
  subgraph Clientes
    C1[Claude]
    C2[OpenCode]
    C3[Orca]
  end
  subgraph Servidor["server.py (FastMCP, stdio)"]
    T1[list_topics]
    T2[search_tutorials]
    T3[get_learning_path]
    T4[get_cheatsheet]
    T5[list_deep_research]
    T6[get_deep_research]
    R[Acceso a ficheros de solo lectura]
  end
  IDX[(index.md)]
  CS[(Chuletas)]
  DR[(Notas de investigación y guías)]
  C1 -- stdio --> Servidor
  C2 -- stdio --> Servidor
  C3 -- stdio --> Servidor
  T1 --> R
  T2 --> R
  T3 --> R
  T4 --> R
  T5 --> R
  T6 --> R
  R --> IDX
  R --> CS
  R --> DR
```

Los datos se leen del disco en cada llamada, así que un cambio en el corpus se refleja al momento sin reiniciar el servidor.

## Herramientas

| Herramienta | Qué hace |
|---|---|
| `list_topics` | Lista los temas y su número de entradas (Orca y Roblox). |
| `search_tutorials(query, topic, level, limit)` | Busca en el índice de tutoriales. |
| `get_learning_path(topic)` | Devuelve la ruta de aprendizaje corta de Orca o Roblox. |
| `get_cheatsheet(topic, max_chars)` | Devuelve la chuleta de un tema. |
| `list_deep_research` | Lista las notas de investigación y las guías oficiales. |
| `get_deep_research(name, max_chars)` | Lee una nota o guía por nombre de fichero. |

Cada herramienta está anotada como de solo lectura para los clientes MCP que respetan esa indicación.

## Decisiones de seguridad y diseño

- **Sin credenciales, sin red, sin escrituras.** El servidor solo abre ficheros dentro de `LEARNING_DOCS_DIR`.
- **Anotaciones de solo lectura en todas las herramientas**, para que los clientes puedan aprobarlas automáticamente sin debilitar el límite de escritura.
- **Búsqueda de documentos por nombre base.** `get_deep_research` recibe un nombre de fichero y lo resuelve solo dentro de las carpetas del corpus, lo que bloquea el path traversal a través de los argumentos de la herramienta.
- **Configuración con una sola variable de entorno** (`LEARNING_DOCS_DIR`) y un valor por defecto bajo el directorio personal, así que no hay nada privado escrito en el código.
- **Autoevaluación con un fichero de preguntas.** `evaluation.xml` contiene diez preguntas de solo lectura que un agente debería poder responder con este servidor. Lo uso como prueba de regresión cuando cambio las descripciones de las herramientas.

## Requisitos

- Python 3.11 o superior.
- [`uv`](https://docs.astral.sh/uv/), que instala `fastmcp` (2.x) automáticamente.

## Ejecutarlo

```bash
export LEARNING_DOCS_DIR=~/docs/orca-roblox   # carpeta con index.md, chuletas y notas
uv run --project /ruta/a/orca-roblox-learning-mcp python server.py
```

Si falta el índice, el servidor devuelve un mensaje que indica qué variable definir.

## Registrarlo en un cliente

Añade una entrada `stdio` que ejecute el comando de arriba. Por ejemplo, en la configuración MCP de Claude Code:

```json
{
  "mcpServers": {
    "learning-index": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--project", "/ruta/a/orca-roblox-learning-mcp", "python", "server.py"],
      "env": { "LEARNING_DOCS_DIR": "/ruta/a/tu/corpus" }
    }
  }
}
```

Sustituye ambas rutas por las tuyas. Los demás clientes usan el mismo comando con su propio formato de configuración.

## Estructura del repositorio

```
server.py          el servidor MCP (seis herramientas)
evaluation.xml     diez preguntas de evaluación de solo lectura
pyproject.toml     metadatos del proyecto y dependencias
uv.lock            dependencias fijadas
```

## Licencia

AGPL-3.0. Ver [LICENSE](LICENSE). `fastmcp` es una dependencia de terceros con su propia licencia; se instala desde PyPI y no está vendorizada aquí.
