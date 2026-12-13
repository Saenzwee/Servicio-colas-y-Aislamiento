# Servicio de Colas y Aislamiento para Procesamiento Pesado

## 1. Información del proyecto

- Universidad Nacional Micaela Bastidas de Apurímac
- Escuela Profesional de Ingeniería Informática y de Sistemas
- Curso: Sistemas Operativos
- Proyecto P3: Servicio de Colas y Aislamiento
- Integrantes:
  - Royer Zamora Sarayse
  - Julio Falcon
  - Yenifer Jara

## 2. Descripción

Servicio de procesamiento asíncrono que permite delegar
trabajos pesados a un Worker Daemon independiente de
las aplicaciones web clientes.

El sistema administra una cola persistente de trabajos,
ejecuta procesos hijos aislados, controla recursos y
registra resultados y métricas de ejecución.

## 3. Arquitectura

```mermaid
flowchart TD
    G10["G10 - Centro de Conciliación :3010"]
    G11["G11 - AulaViva :3011"]
    API["API REST Flask :8085"]
    DB[("SQLite WAL")]
    SOCKET["Socket UNIX"]
    WORKER["Worker Daemon"]
    HIJO["Proceso hijo aislado"]
    RESULT["Resultados"]
    SYSTEMD["systemd"]

    G10 --> API
    G11 --> API
    API --> DB
    API --> SOCKET
    SOCKET --> WORKER
    DB <--> WORKER
    WORKER --> HIJO
    HIJO --> RESULT
    SYSTEMD --> API
    SYSTEMD --> WORKER
```

La integración de los clientes G10 y G11 está pendiente
de validación end-to-end.

## 4. Tecnologías utilizadas

- Ubuntu Server
- Python 3.14
- Flask
- SQLite en modo WAL
- systemd
- cgroups v2
- UNIX Domain Sockets
- Git y GitHub

## 5. Estructura del repositorio

```text
Servicio-colas-y-Aislamiento/
├── src/
│   ├── handlers/
│   ├── app.py
│   ├── config.py
│   ├── control_socket.py
│   ├── database.py
│   ├── isolation.py
│   ├── metrics.py
│   ├── recovery.py
│   ├── resultados.py
│   ├── result_routes.py
│   ├── retry.py
│   ├── security.py
│   ├── validators.py
│   ├── worker.py
│   └── worker_fork.py
├── scripts/
├── systemd/
├── tests/
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

El repositorio contiene exclusivamente el servicio Worker Daemon
y las evidencias experimentales depuradas.

## 6. Mecanismos de sistemas operativos

| Mecanismo | Aplicación |
|---|---|
| fork() | Creación de procesos hijos |
| wait4() | Supervisión y métricas del proceso hijo |
| setsid() | Separación de sesiones y grupos de procesos |
| SIGTERM | Terminación controlada |
| SIGKILL | Terminación forzada |
| RLIMIT_CPU | Límite de CPU por proceso |
| RLIMIT_AS | Límite de espacio de memoria virtual |
| RLIMIT_NOFILE | Límite de archivos abiertos |
| cgroups v2 | Control de recursos del servicio |
| Socket UNIX | Comunicación entre API y Worker |
| systemd | Inicio automático y recuperación |
| SQLite WAL | Persistencia de la cola |
| PrivateTmp | Aislamiento de directorios temporales |

## 7. Límites de recursos

| Recurso | Configuración |
|---|---|
| CPU del servicio Worker | 50% de un núcleo |
| Memoria del servicio Worker | 256 MiB |
| Máximo de tareas | 64 |
| CPU por proceso hijo | 10 s suave / 12 s duro |
| Espacio virtual por proceso hijo | 256 MiB |
| Archivos abiertos por proceso hijo | 64 |
| Timeout por trabajo | 15 segundos |
| Gracia de terminación | 5 segundos |
| Intentos máximos | 3 |
| Prioridades | 1 a 10 |

## 8. Instalación nueva

Clonar el repositorio:

```bash
git clone -b entrega-final https://github.com/Saenzwee/Servicio-colas-y-Aislamiento.git

cd Servicio-colas-y-Aislamiento
```

Preparar dependencias, usuario y directorios:

```bash
sudo bash scripts/setup.sh
```

Instalar y activar los servicios:

```bash
sudo bash scripts/deploy.sh
```

El despliegue inicializa la base de datos cuando no
existe y conserva la base de datos existente.

Para instalaciones antiguas, revisar el procedimiento
de migración antes de ejecutar el despliegue.

La inicialización de una base de datos nueva fue
validada en un entorno aislado. La instalación completa
en una máquina virtual limpia permanece pendiente.

## 9. Firewall

El script scripts/firewall.sh configura UFW para
permitir SSH y restringir conexiones entrantes.

Revisar las reglas antes de ejecutarlo, especialmente
si el servidor aloja otras aplicaciones web.

```bash
sudo bash scripts/firewall.sh
```

## 10. Directorios de instalación

| Directorio | Finalidad |
|---|---|
| /opt/workerd/src | Código instalado |
| /opt/workerd/venv | Entorno virtual |
| /var/lib/workerd | Base de datos |
| /var/lib/workerd/results | Resultados |
| /var/log/workerd | Registros |
| /etc/workerd | Configuración privada |
| /run/workerd | Socket UNIX |

## 11. Administración de servicios

```bash
sudo systemctl status workerd-api
sudo systemctl status workerd

sudo systemctl restart workerd

sudo journalctl -u workerd-api -f
sudo journalctl -u workerd -f

sudo tail -f /var/log/workerd/worker.log
```

Verificar disponibilidad de la API:

```bash
curl http://127.0.0.1:8085/health
```

La comprobación health verifica la API y la conexión
SQLite, no el funcionamiento completo del Worker.

## 12. Seguridad

Cada cliente utiliza una API Key independiente.

Las credenciales reales se almacenan fuera del
repositorio, en la configuración privada del servicio.

Los clientes solo pueden consultar sus propios
trabajos, resultados y métricas.

La eliminación está permitida únicamente para trabajos
propios que se encuentren pendientes.

El servicio se ejecuta con un usuario sin privilegios
administrativos denominado workerd.

La API escucha en 127.0.0.1:8085 en la instalación
del laboratorio.

No se deben exponer las API Keys en el frontend.

## 13. Endpoints de la API

| Método | Ruta | Descripción |
|---|---|---|
| GET | /health | Estado de API y SQLite |
| POST | /jobs | Registrar trabajo |
| GET | /jobs | Listar trabajos propios |
| GET | /jobs/{id} | Consultar trabajo propio |
| DELETE | /jobs/{id} | Eliminar trabajo propio pendiente |
| GET | /jobs/{id}/result | Descargar resultado |
| GET | /jobs/{id}/metrics | Métricas individuales |
| GET | /metrics | Métricas agregadas del cliente |

Excepto /health, las operaciones requieren la
cabecera X-API-Key.

## 14. Tipos de trabajo

| Tipo | Función |
|---|---|
| reporte | Generación de reportes |
| estadisticas | Procesamiento estadístico |
| procesamiento_cpu | Carga computacional mediante SHA-256 |
| exportar_csv | Exportación de datos CSV |
| hash_documento | Verificación de integridad mediante SHA-256 |

## 15. Ejemplo de registro de trabajo

Configurar previamente WORKERD_API_KEY_G10 en el
entorno privado de la terminal.

```bash
curl -X POST http://127.0.0.1:8085/jobs \
-H "Content-Type: application/json" \
-H "X-API-Key: $WORKERD_API_KEY_G10" \
-d '{
    "job_type": "estadisticas",
    "payload": {
        "datos": [10, 20, 30, 40, 50]
    },
    "priority": 5
}'
```

La API devuelve HTTP 201 y el identificador del trabajo.

Estados posibles:

- pending
- running
- completed
- failed

La cola selecciona primero los trabajos de mayor
prioridad y luego los de menor identificador.

## 16. Pruebas realizadas

- Registro y ejecución de trabajos.
- Persistencia de la cola.
- Ejecución por prioridad.
- Validación de solicitudes.
- Terminación por timeout.
- Reintentos automáticos.
- Recuperación del Worker mediante systemd.
- Supervisión y recuperación del socket UNIX.
- Verificación de cgroups y límites de recursos.
- Aislamiento de consultas entre clientes.
- Aislamiento de eliminación entre clientes.
- Generación de resultados.
- Prueba de carga concurrente.
- Inicio automático después de reiniciar el servidor.
- Inicialización aislada de una base de datos nueva.
- Manejo de errores al registrar resultados.

## 17. Resultados de carga

Prueba sintética de 20 solicitudes concurrentes,
con 10 000 valores numéricos por trabajo.

| Indicador | Resultado |
|---|---:|
| Solicitudes | 20 |
| Trabajos completados | 20 |
| Trabajos fallidos | 0 |
| Valores procesados | 200000 |
| Tiempo de registro del lote | 1.327 s |
| Tiempo total observado | 14.723 s |
| Latencia promedio de registro | 592.493 ms |
| Rendimiento observado | 1.358 trabajos/s |
| Tiempo promedio de ejecución | 136.382 ms |
| CPU promedio por trabajo | 53.587 ms |
| Memoria RSS máxima observada | 17192 KiB |

Las solicitudes HTTP fueron concurrentes.
El Worker procesa un trabajo a la vez.

Estos resultados corresponden a una prueba sintética
independiente, no a una comparación antes y después
de integrar los sistemas G10 y G11.

La evidencia resumida se encuentra en:

docs/evidencias/worker/prueba_carga_20.json

Para repetir la prueba, configurar las dos API Keys
en el entorno privado y ejecutar desde el repositorio:

```bash
python3 tests/prueba_carga.py
```

La prueba registra 20 trabajos nuevos en la base de
datos y genera una evidencia JSON local.

## 18. Integraciones reales

Este repositorio distribuye exclusivamente el servicio
Worker Daemon desarrollado por el equipo P3.

Los proyectos G10 y G11 son aplicaciones externas
utilizadas para validar el servicio.

Su codigo fuente no forma parte de esta publicacion.
Se incluyen las descripciones tecnicas y las evidencias
experimentales depuradas de las integraciones.


### 18.1. G10 - Centro de Conciliacion Esperanza Viva

Tecnologias: Node.js, Express, Astro y MySQL.

Puerto del backend: 3010.

El sistema delega la verificacion de integridad
documental al Worker mediante el trabajo hash_documento.

Flujo de procesamiento:

1. El director solicita verificar un documento.
2. El backend valida la autorizacion.
3. El documento permitido se codifica en Base64.
4. Se registra un trabajo en la API del Worker.
5. El Worker calcula SHA-256 en un proceso hijo aislado.
6. El backend recupera el resultado.
7. Se compara con el hash de referencia.
8. Se registra el resultado en MySQL.
9. La interfaz muestra el estado de integridad.

Se verifico la deteccion de modificaciones y la
restauracion de un documento ficticio de prueba.

### 18.2. G11 - AulaViva

Tecnologias: Astro, TypeScript, Node.js y MySQL.

Puerto de la aplicacion: 3011.

La integracion permite delegar:

- Procesamiento estadistico academico.
- Generacion de reportes CSV.

El procesamiento estadistico utiliza 1655 inscripciones.
La exportacion CSV contiene informacion agregada
de 30 cursos.

Flujo de procesamiento:

1. El administrador solicita el procesamiento.
2. El backend consulta los datos en MySQL.
3. Se registra un trabajo en el Worker.
4. El Worker ejecuta un proceso hijo aislado.
5. El backend consulta el estado y recupera el resultado.
6. Se almacenan resultados y metricas en MySQL.
7. La interfaz presenta los resultados al administrador.

Se verifico la equivalencia de los ocho indicadores
estadisticos con tolerancia numerica de 0.000001.

Los archivos CSV locales y los generados por el Worker
presentaron el mismo SHA-256 en la prueba realizada.

### 18.3. Comunicacion entre sistemas

Ambas aplicaciones utilizan el Worker en el puerto 8085.

En el laboratorio, las aplicaciones se ejecutan en
Windows y el Worker en Ubuntu Server sobre VirtualBox.

La comunicacion utiliza un tunel SSH:

    ssh -N -L 127.0.0.1:8085:127.0.0.1:8085 -p 2222 saenz@127.0.0.1

Los clientes utilizan credenciales independientes.
Las API Keys permanecen exclusivamente en el backend.

## 19. Resultados experimentales

Se realizaron pruebas secuenciales y concurrentes
de 50 solicitudes por modalidad.

### 19.1. Comparacion G10

| Procesamiento | Modalidad | Latencia media (ms) | Lote (s) |
|---|---|---:|---:|
| Local | Secuencial | 16.058 | 0.804 |
| Worker | Secuencial | 2512.868 | 125.652 |
| Local | Concurrente | 440.334 | 0.682 |
| Worker | Concurrente | 12299.760 | 18.602 |

El Worker completo 100 de 100 trabajos.

### 19.2. Comparacion G11

| Procesamiento | Modalidad | Latencia media (ms) | Lote (s) |
|---|---|---:|---:|
| Local | Secuencial | 584.366 | 29.222 |
| Worker | Secuencial | 2458.418 | 122.936 |
| Local | Concurrente | 3676.804 | 6.282 |
| Worker | Concurrente | 22071.300 | 38.642 |

El Worker completo 100 de 100 trabajos.

### 19.3. Recursos del proceso hijo

| Grupo | Modalidad | CPU media (ms) | RSS maxima (MiB) |
|---|---|---:|---:|
| G10 | Secuencial | 9.175 | 17.332 |
| G10 | Concurrente | 15.395 | 17.336 |
| G11 | Secuencial | 23.166 | 16.297 |
| G11 | Concurrente | 105.804 | 16.297 |

Las mediciones del servidor local y del proceso hijo
no representan necesariamente el mismo alcance.

### 19.4. Interpretacion

El envio concurrente redujo la duracion del lote
del Worker frente al envio secuencial:

- G10: reduccion aproximada del 85.20%.
- G11: reduccion aproximada del 68.57%.

El procesamiento local fue mas rapido en las cargas
experimentales evaluadas.

El aporte del Worker consiste principalmente en:

- Aislamiento de procesos.
- Control de recursos.
- Persistencia de trabajos.
- Recuperacion automatica.
- Separacion de clientes.
- Centralizacion del procesamiento.

No se afirma una mejora general de velocidad frente
al procesamiento local.

## 20. Evidencias experimentales

Las evidencias depuradas se encuentran en:

    docs/evidencias/

Para verificar su integridad:

    sha256sum --strict -c docs/evidencias/SHA256SUMS.txt

Las mediciones originales se depuraron para evitar
la inclusion de datos innecesarios.

La linea base G10 fue reconstruida a partir del
registro previo de resultados. No se dispone de
su JSON experimental original.

## 21. Limitaciones

- Entorno experimental basado en VirtualBox.
- Procesamiento de un trabajo a la vez.
- Sobrecarga de HTTP, cola y consultas de estado.
- Diferentes alcances de medicion de CPU y memoria.
- Flask utiliza su servidor de desarrollo en el
  entorno controlado del laboratorio.
- Instalacion integral en una VM nueva pendiente
  de validacion independiente.
- El codigo fuente de G10 y G11 no se distribuye
  en este repositorio.

## 22. Conclusiones

El Worker Daemon permite centralizar trabajos de
procesamiento mediante una API REST y una cola
persistente basada en SQLite.

La utilizacion de fork, wait4, limites de recursos,
sockets UNIX, systemd y cgroups permite aplicar
mecanismos del sistema operativo a sistemas reales.

Las pruebas realizadas demostraron la integracion
funcional con G10 y G11, la recuperacion ante fallos
y la separacion de trabajos entre clientes.

## 23. Repositorio

Repositorio oficial del proyecto P3:

https://github.com/Saenzwee/Servicio-colas-y-Aislamiento

## Documentación y sustentación final

- [Informe técnico final del Proyecto P3 (PDF)](docs/Informe_Tecnico.pdf)
- [Diapositivas de sustentación (PPTX)](slides/P3_Worker_Daemon.pptx)

