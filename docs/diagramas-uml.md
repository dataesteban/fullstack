# H2O-LAB: diagramas UML

Describen el sistema de la rama `v2.0` al 31 de diciembre de 2026.

## 1. Casos de uso

```mermaid
flowchart LR
    admin([Administrador])
    sec([Admin. secundario])
    adm([Administrativo])

    subgraph H2OLAB[H2O-LAB]
        uc1((Iniciar y cerrar sesión))
        uc2((Gestionar usuarios))
        uc3((Gestionar clientes))
        uc4((Gestionar parámetros))
        uc5((Gestionar encargados))
        uc6((Registrar y eliminar muestra))
        uc7((Consultar y editar muestra))
        uc8((Gestionar resultados con IRCA))
        uc9((Informe PDF y Excel))
        uc10((Enviar informe por correo))
    end

    admin --> uc1 & uc2 & uc3 & uc4 & uc5 & uc6 & uc7 & uc8 & uc9 & uc10
    sec --> uc1 & uc2 & uc3 & uc4 & uc5 & uc6 & uc7 & uc8 & uc9 & uc10
    adm --> uc1 & uc7 & uc8 & uc9 & uc10
```

- El Admin. secundario no puede crear, modificar ni eliminar cuentas de Administrador.
- El correo se envía desde la web; escritorio y móvil no lo envían.
- El móvil además guarda muestras nuevas sin conexión.

## 2. Componentes y despliegue

```mermaid
flowchart TB
    nav[Navegador]
    desk[Escritorio Windows<br/>Python, customtkinter]
    movil[Móvil Android<br/>Python, KivyMD]
    cola[(Muestras por enviar<br/>en el teléfono)]
    core[[h2olab.core<br/>cliente de la API compartido]]

    subgraph PC[Equipo servidor]
        web[Rutas web]
        api[API REST /api]
        srv[FormRequest y servicios<br/>permisos, validación, IRCA]
        db[(MySQL 8)]
    end
    smtp[Servidor SMTP]

    nav -->|HTTP, sesión y CSRF| web
    desk --- core
    movil --- core
    movil --- cola
    core -->|HTTP, token| api
    web --> srv
    api --> srv
    srv -->|SQL| db
    web -->|SMTP| smtp
```

## 3. Modelo de datos

Las líneas continuas son llaves foráneas; las punteadas son relaciones que solo cuida la aplicación.

```mermaid
erDiagram
    departamentos ||--o{ muestra : "ubica"
    municipios ||--o{ muestra : "ubica"
    departamentos ||..o{ municipios : "contiene"
    usuario_cliente ||..o{ muestra : "documento"
    muestra ||..o{ resultado : "id_muestra"
    users ||..o{ resultado : "id_encargado"
    users ||--o{ api_tokens : "tiene"
    users ||--o{ sample_submission_keys : "envía"
    muestra |o..o{ sample_submission_keys : "sample_id"

    muestra {
        int id_muestra PK
        int documento
        date fecha_muestreo
        date fecha_rrecepcion
        string punto_muestreo
        enum tipo_muestra
        int id_departamento FK
        int id_municipio FK
    }
    resultado {
        int id_resultado PK
        int id_muestra
        int id_encargado
        date fecha_resultado
        string conductividad
        string cloro
        string turbiedad
        string color
        string coliformes
        string ecoli
        string ph
        decimal irca
        string nivel_riesgo
        string resultado
    }
    parametros {
        int id_parametro PK
        string nom_bd
        string Nom_parametro
        string Unidad_medida
        string minimo
        string maximo
        decimal puntaje_irca
    }
    usuario_cliente {
        int idCliente PK
        int documento UK
        string NombreCompleto
    }
    users {
        bigint id PK
        string email UK
        string password
        int Tipo_usuario
        int estado
    }
    api_tokens {
        bigint id PK
        bigint user_id FK
        char token_hash UK
        datetime expires_at
    }
    sample_submission_keys {
        bigint id PK
        bigint user_id FK
        char submission_key
        char payload_hash
        bigint sample_id
    }
    encargado_muestra {
        int id_encargado PK
        string Nombre_completo
        enum Cargo
    }
    departamentos {
        int id_departamento PK
        string DepNombre
    }
    municipios {
        int id_municipio PK
        int id_departamento
        string CiuNombre
    }
```

`parametros` no se relaciona por llave: cada fila define los límites de la columna de `resultado` que indica `nom_bd`.
`encargado_muestra` es un catálogo independiente; `resultado.id_encargado` es el usuario que firma.

## 4. Clases principales del servidor

```mermaid
classDiagram
    class muestrasController
    class resultadoController
    class ApiSampleController
    class ApiResultController
    class AppFormRequest {
        +validateResolved()
    }
    class SampleSubmissionService {
        +create(userId, key, data)
    }
    class SampleService {
        +save(sample, data)
        +delete(sample)
    }
    class ResultService {
        +create(data, userId)
        +update(result, data, userId)
        +preview(values)
    }
    class ParameterCatalog {
        +getLimits()
    }
    class IrcaCalculator {
        +calculate(values, limits)
    }
    class RiskLevel {
        +classify(irca)
    }

    AppFormRequest <|-- SampleRequest
    AppFormRequest <|-- ResultRequest
    muestrasController ..> SampleRequest
    ApiSampleController ..> SampleRequest
    resultadoController ..> ResultRequest
    ApiResultController ..> ResultRequest
    muestrasController ..> SampleService
    ApiSampleController ..> SampleSubmissionService
    SampleSubmissionService ..> SampleService
    resultadoController ..> ResultService
    ApiResultController ..> ResultService
    ResultService ..> ParameterCatalog
    ResultService ..> IrcaCalculator
    ResultService ..> RiskLevel
```

## 5. Secuencia: registrar un resultado con IRCA

```mermaid
sequenceDiagram
    actor U as Usuario
    participant A as Aplicación
    participant S as Servidor
    participant DB as MySQL

    U->>A: Escribe los valores medidos
    A->>S: Vista previa
    S-->>A: IRCA, nivel y cumplimiento (no guarda)
    U->>A: Guardar
    A->>S: Crear resultado
    S->>S: Valida permisos y datos
    S->>DB: Lee límites y puntajes
    S->>S: Calcula IRCA, nivel y veredicto
    S->>DB: Guarda el resultado
    S-->>A: Resultado guardado
```

El veredicto y el IRCA que envíe el cliente se ignoran.

## 6. Secuencia: muestra registrada sin conexión

```mermaid
sequenceDiagram
    actor U as Usuario
    participant M as Móvil
    participant S as API

    U->>M: Guardar muestra
    M->>M: Guarda en el teléfono con una clave de envío
    loop Hasta que el servidor confirme, con la app abierta
        M->>S: POST /api/muestras con X-Clave-Envio
        alt Primera vez
            S-->>M: 201 muestra creada
        else La clave ya se usó con los mismos datos
            S-->>M: 200 la misma muestra
        else Sin conexión o error del servidor
            M->>M: Conserva y reintenta
        else Datos rechazados
            M-->>U: Muestra el motivo para corregir
        end
    end
    M->>M: Quita la muestra de "Por enviar"
```
