# H2O-LAB – Diagramas UML

Describen el sistema tal como está en el código y en la base de datos al 31 de diciembre de 2026.

## 1. Casos de uso

```mermaid
flowchart LR
    admin([Administrador])
    sec([Admin. secundario])
    adm([Administrativo])

    subgraph H2OLAB[H2O-LAB]
        uc1((Iniciar sesión))
        uc2((Gestionar usuarios))
        uc3((Gestionar clientes))
        uc4((Gestionar parámetros))
        uc5((Gestionar encargados))
        uc6((Registrar muestra))
        uc7((Eliminar muestra))
        uc8((Consultar y editar muestra))
        uc9((Registrar y consultar resultados))
        uc10((Exportar y enviar resultados))
    end

    admin --> uc1 & uc2 & uc3 & uc4 & uc5 & uc6 & uc7 & uc8 & uc9 & uc10
    sec --> uc1 & uc2 & uc3 & uc4 & uc5 & uc6 & uc7 & uc8 & uc9 & uc10
    adm --> uc1 & uc8 & uc9 & uc10
```

El administrador secundario no puede modificar ni eliminar cuentas de administrador.

## 2. Componentes y despliegue

```mermaid
flowchart TB
    subgraph PC[Equipo servidor]
        web[Aplicación web<br/>Laravel 7 · PHP 7.4 · Vue]
        desk[Aplicación de escritorio<br/>Python · customtkinter]
        db[(MySQL 8<br/>h2o-lab)]
    end
    nav[Navegador]
    movil[Aplicación móvil Android<br/>Python · KivyMD]
    smtp[Servidor de correo]

    nav -->|HTTP| web
    web -->|SQL| db
    desk -->|SQL| db
    movil -->|SQL por red local, TCP 3306| db
    web -->|SMTP| smtp
```

Las tres aplicaciones comparten la base de datos; la de escritorio y la móvil no pasan por la aplicación web.

## 3. Modelo de datos

Solo `muestra` tiene llaves foráneas declaradas (a `departamentos` y `municipios`). Las relaciones punteadas son lógicas: la base de datos no las garantiza.

```mermaid
erDiagram
    departamentos ||--o{ muestra : "ubica"
    municipios ||--o{ muestra : "ubica"
    departamentos ||..o{ municipios : "contiene"
    usuario_cliente ||..o{ muestra : "documento"
    muestra ||..o{ resultado : "id_muestra"
    users ||..o{ resultado : "id_encargado"

    muestra {
        int id_muestra PK
        int documento
        date fecha_rrecepcion
        date fecha_muestreo
        string punto_muestreo
        enum tipo_muestra
        int id_departamento FK
        int id_municipio FK
    }
    resultado {
        int id_resultado PK
        int id_muestra
        date fecha_resultado
        string conductividad
        string cloro
        string turbiedad
        string color
        string coliformes
        string ecoli
        string resultado
    }
    usuario_cliente {
        int idCliente PK
        int documento UK
        string NombreCompleto
        string Correo
    }
    users {
        bigint id PK
        string name
        string email
        string password
        int Tipo_usuario
        int estado
    }
    departamentos {
        int id_departamento PK
        string DepNombre
    }
    municipios {
        int id_municipio PK
        string CiuNombre
        int id_departamento
    }
    encargado_muestra {
        int id_encargado PK
        string Nombre_completo
        enum Cargo
    }
    parametros {
        int id_parametro PK
        string Nom_parametro
        string Unidad_medida
        string minimo
        string maximo
    }
```

## 4. Clases principales de la aplicación web

```mermaid
classDiagram
    class muestrasController {
        +store(request)
        +update()
        +verMas()
        +buscarMuestra()
    }
    class resultadoController {
        +store(request)
        +update()
        +verMas()
        +buscarResultado()
        +exportExcel()
    }
    class UsersController {
        +store(request)
        +destroy(id)
        +deshabilitar()
    }
    class MailController {
        +basic_email()
    }
    class muestrasModel
    class resultadoModel
    class usuario_clienteModel
    class usersModel

    muestrasController ..> muestrasModel
    muestrasController ..> usuario_clienteModel
    resultadoController ..> resultadoModel
    resultadoController ..> muestrasModel
    UsersController ..> usersModel
```

## 5. Secuencia: registrar un resultado

```mermaid
sequenceDiagram
    actor U as Usuario
    participant V as Vista
    participant C as resultadoController
    participant DB as MySQL

    U->>V: Elige "Registrar resultado" en una muestra
    V-->>U: Formulario con los parámetros medidos
    U->>V: Diligencia y guarda
    V->>C: POST /v_resultadoStore
    C->>DB: INSERT en resultado
    DB-->>C: Confirmación
    C-->>V: Redirección
    V-->>U: Lista de resultados actualizada
```
