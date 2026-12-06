# AgroTrace · Control de cupos de café y análisis con SQL

Demo pública con datos ficticios, una API en Django y consultas SQL reproducibles en SQLite.

[Ver consultas SQL](analytics_queries.sql) · [Leer la bitácora](docs/bitacora.md) · [Probar la API en local](#probar-en-local)

En mi trabajo con AgroTrace me surgió una pregunta sobre el acopio de café. Si el total recibido todavía está por debajo del cupo de la campaña, ¿puede haber un productor que ya se pasó de su límite?

Para probarlo preparé un ejemplo con tres productores y cinco entregas ficticias. Primero sumé los kilos de toda la campaña. Se recibieron 2.025 kg de los 2.300 kg previstos. El saldo neto era de 275 kg. Después hice la misma cuenta para cada productor.

![Café recibido frente al cupo individual. P-001 entregó 600 de 1.000 kg, P-002 entregó 800 de 800 kg y P-003 entregó 625 de 500 kg.](docs/acopio.svg)

P-003 entregó 300 kg y después otros 325 kg. Con un cupo de 500 kg, su saldo quedó en −125 kg. Si lo hubiera dejado en cero, habría quedado igual que P-002, que entregó justo lo previsto.

Por eso calculé el saldo por productor dentro de cada campaña y conservé los valores negativos. Así puedo identificar qué entregas revisaría primero y por cuántos kilos se superó el cupo. Los 400 kg que le quedan a P-001 no compensan el exceso de P-003.

## Tres preguntas que resolví con SQL

Para estudiar los predios usé una segunda base de ejemplo en SQLite, separada de la de acopio. Quería ver cómo cambiaba la respuesta según qué registros contaba y en qué momento los filtraba.

### ¿Qué predios revisaría al cierre de la campaña?

En abril de 2026, la auditoría del Predio Demo A registró uso de insumos prohibidos. En junio, la siguiente auditoría ya no lo registró. Si buscaba primero las auditorías con esa observación, el predio seguía apareciendo por el registro de abril.

Elegí primero la última auditoría de cada predio en la campaña con ROW_NUMBER. Después busqué cuáles figuraban como orgánicos y registraban uso de insumos prohibidos. En 2026 solo quedó el Predio Demo B. En 2025 aparece el C.

### ¿Cuántos productores y hectáreas tienen el indicador EUDR marcado?

Al unir productores, predios y parcelas, encontré tres filas en Norte. Las tres parcelas pertenecen a la misma persona. Usé COUNT(DISTINCT) para contarla una sola vez y sumé las hectáreas de cada parcela.

| Departamento | Productores distintos | Superficie |
| --- | ---: | ---: |
| Norte | 1 | 15 ha |
| Sur | 1 | 6 ha |

El indicador es ficticio. La consulta solo resume lo que figura en la base y no acredita cumplimiento normativo.

### ¿A qué altitud se cultiva cada variedad?

Una parcela de 8 ha tiene 6 ha de Caturra y 2 ha de Bourbon. Para evitar contar las 8 ha dos veces, sumé la superficie asignada a cada variedad. Tomé las parcelas con altitud conocida y usé HAVING para quedarme con las variedades que superan las 5 ha.

| Variedad | Superficie con altitud conocida | Altitud media por parcela |
| --- | ---: | ---: |
| Bourbon | 6 ha | 1.700 m |
| Caturra | 9 ha | 1.600 m |
| Typica | 6 ha | 1.300 m |

Cada parcela pesa igual en el promedio. Para Typica quedaron fuera 10 ha sin dato de altitud. Por eso las 6 ha de la tabla representan solo la parte que pude comparar.

## Cómo probar las consultas

Desde la raíz del repositorio alcanza con tener Python instalado. Cada comando carga los datos ficticios de analytics_example.sql en memoria, ejecuta una consulta de analytics_queries.sql y muestra el SQL junto con el resultado.

```bash
python consultas_demo.py riesgo --campana 2026
python consultas_demo.py riesgo --campana 2025
python consultas_demo.py eudr
python consultas_demo.py variedades
```

Para comprobar los resultados de los ejemplos, ejecutá python -m unittest test_consultas desde la misma carpeta.

## Cómo organicé los datos

<details>
<summary>Ver los dos diagramas entidad-relación</summary>

En la aplicación de acopio, cada productor tiene como máximo un cupo por campaña. Una entrega siempre corresponde a un cupo. Esto permite sumar varias entregas sin mezclar campañas.

```mermaid
erDiagram
    PRODUCTOR ||--o{ CUPO : tiene
    CAMPANA ||--o{ CUPO : agrupa
    CUPO ||--o{ ENTREGA : recibe
    PRODUCTOR {
        int id PK
        string codigo UK
    }
    CAMPANA {
        int id PK
        string codigo UK
    }
    CUPO {
        int id PK
        int productor_id FK
        int campana_id FK
        int limite_kg
    }
    ENTREGA {
        int id PK
        int cupo_id FK
        int peso_kg
    }
```

En el ejemplo de SQL, las auditorías corresponden al predio y las variedades a la parcela. Usé nombres cortos en el diagrama. La tabla PlanCampana guarda las auditorías.

```mermaid
erDiagram
    PRODUCTOR ||--o{ PREDIO : tiene
    PREDIO ||--o{ PARCELA : contiene
    PREDIO ||--o{ PLANCAMPANA : registra
    PARCELA ||--o{ VARIEDADPARCELA : incluye
    PRODUCTOR {
        int id PK
        string numero_documento UK
    }
    PREDIO {
        int id_predio PK
        int productor_id FK
        string departamento
        int eudr_compliant
    }
    PARCELA {
        int id_parcela PK
        int predio_id FK
        float hectareas
        int altitud
    }
    PLANCAMPANA {
        int id PK
        int predio_id FK
        int anio_campana
        string fecha_auditoria
        string estatus_general
        int uso_insumos_prohibidos
    }
    VARIEDADPARCELA {
        int parcela_id PK, FK
        string nombre_variedad PK
        float hectareas_sembradas
    }
```

</details>

## Cómo comprobé los saldos en la API

Usé Django y SQLite para calcular los saldos. Probé qué pasa cuando un productor todavía tiene cupo, cuando llega justo al límite y cuando lo supera. También comprobé que las entregas de otra campaña no cambien esos resultados.

Usé Codex como apoyo para implementar la demo, preparar datos ficticios y escribir pruebas. Definí los casos que quería distinguir y comprobé las cuentas con las entregas de ejemplo. Dejé esa revisión en docs/bitacora.md.

La explicación con Gemini es opcional. Solo recibe cinco indicadores agregados. Si falla, la API sigue devolviendo los mismos datos por productor.

## Probar en local

<details>
<summary>Instalación, respuesta de la API y pruebas en Django</summary>


Usá Python 3.10 a 3.14. Ejecutá estos comandos desde la raíz del repositorio en PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py loaddata acopio_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

En Linux o macOS usá python3 para crear el entorno y .venv/bin/python para los demás comandos. En otra terminal, consultá el endpoint. En Linux o macOS usá curl en lugar de curl.exe.

```powershell
curl.exe -i http://127.0.0.1:8000/api/campanas/demo-2026/acopio/
```

La campaña de ejemplo devuelve HTTP 200 con este JSON.

```json
{
  "campana": "demo-2026",
  "resumen": {
    "productores_con_cupo": 3,
    "cupo_total_kg": 2300,
    "acopiado_total_kg": 2025,
    "productores_con_desvio": 1,
    "exceso_total_kg": 125
  },
  "productores": [
    {"productor": "P-001", "cupo_kg": 1000, "acopiado_kg": 600, "saldo_kg": 400, "desvio": false},
    {"productor": "P-002", "cupo_kg": 800, "acopiado_kg": 800, "saldo_kg": 0, "desvio": false},
    {"productor": "P-003", "cupo_kg": 500, "acopiado_kg": 625, "saldo_kg": -125, "desvio": true}
  ]
}
```

Con /api/campanas/inexistente/acopio/ obtenés HTTP 404 y {"error":"campana_inexistente"}.

### Explicación opcional

Agregá ?explicar=1 a la petición. El modo predeterminado es simulado y usa el resumen para redactar una explicación sin conexión.

```powershell
curl.exe -i "http://127.0.0.1:8000/api/campanas/demo-2026/acopio/?explicar=1"
```

Para usar Gemini, configurá AGROTRACE_EXPLICADOR=gemini y una clave propia en la variable de entorno GEMINI_API_KEY antes de arrancar Django. GEMINI_MODEL permite cambiar el modelo y por defecto es gemini-3.5-flash. La petición al proveedor contiene una instrucción y los cinco indicadores agregados de resumen.

Si falla el proveedor, el endpoint mantiene HTTP 200 y los mismos indicadores. El campo adicional queda así.

```json
{"explicacion": {"modo": "gemini", "estado": "no_disponible", "texto": null}}
```

### Verificar y diagnosticar

```powershell
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py test acopio.tests.AcopioTests.test_exceso_conserva_saldo_negativo_y_marca_desvio
```

1. Contrastá el resultado de P-003 con las dos entregas de la carga ficticia en acopio/fixtures/acopio_demo.json. El cálculo es 500 - (300 + 325) = -125 kg.
2. Si la campaña de ejemplo devuelve 404, comprobá el código demo-2026 y corré manage.py loaddata acopio_demo desde la raíz.
3. Si falla la explicación, revisá la terminal de Django. En modo Gemini, comprobá la configuración del modelo y de la clave. La prueba de fallo simula un tiempo de espera agotado y compara el JSON completo de indicadores con la respuesta sin explicación.

La guía en docs/runbook-acopio.md explica cómo reproducir la caída del proveedor y verificar la recuperación. GitHub Actions ejecuta las pruebas con Python 3.10 y 3.14 al abrir o actualizar un pull request hacia main y al subir cambios a esa rama.

</details>
