# Evidencias experimentales del Worker Daemon

## Objetivo

Documentar las pruebas de rendimiento, procesamiento
concurrente e integracion con los proyectos G10 y G11.

## Contenido

- worker/: prueba de carga concurrente de 20 trabajos.
- G10/: mediciones de integridad documental mediante SHA-256.
- G11/: mediciones locales y mediante procesamiento aislado.
- comparativas/: tablas consolidadas de resultados.
- SHA256SUMS.txt: manifiesto de integridad de archivos.

## Metodologia

Se realizaron pruebas secuenciales y concurrentes de
50 solicitudes por modalidad para cada integracion.

G10 utiliza el procesamiento de integridad documental.
G11 utiliza el procesamiento estadistico academico.

Las mediciones incluyen tiempo de registro, latencia,
duracion del lote, rendimiento, CPU y memoria.

## Procedencia

Los archivos JSON publicados son versiones depuradas
de los registros experimentales originales.

Se conservaron indicadores numericos y booleanos,
excluyendo payloads y otros campos innecesarios.

El SHA256 de origen identifica el archivo experimental
original antes de su depuracion.

El archivo G10_local_reconstruido.csv contiene resultados
recuperados del registro previo de las pruebas.
No constituye el archivo experimental original.

Los archivos individuales y consolidados de G11
contienen mediciones de las mismas ejecuciones.
No deben contabilizarse como pruebas independientes.

## Limitaciones

- La latencia incluye comunicacion HTTP, espera en cola
  y consultas periodicas del estado del trabajo.
- El procesamiento concurrente corresponde al envio
  concurrente de solicitudes, no a 50 procesos hijos
  ejecutandose simultaneamente.
- La memoria del servidor local y la memoria pico del
  proceso hijo representan alcances diferentes.
- El consumo de CPU local y del proceso hijo tampoco
  representa necesariamente el mismo alcance.
- No se dispone del JSON original de la linea base G10.
- Las pruebas corresponden a un entorno de laboratorio.

## Resultados

La prueba de carga del Worker completo 20 de 20 trabajos.

G10 completo 100 de 100 trabajos mediante el Worker.
G11 completo 100 de 100 trabajos mediante el Worker.

El envio concurrente redujo la duracion total del lote
frente al envio secuencial.

El procesamiento local fue mas rapido en las cargas
experimentales evaluadas.

El aporte del Worker consiste principalmente en el
aislamiento, control de recursos, persistencia,
supervision y recuperacion automatica.

## Verificacion

Desde la raiz del repositorio:

    sha256sum --strict -c docs/evidencias/SHA256SUMS.txt
