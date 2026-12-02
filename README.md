# Partitura

Prototipo de la actividad **Orquestando Códigos: La Sinfonía de los Sistemas** (Arquitectura de Software).

Casa Lírica Andina deja la taquilla monolítica y pasa a una compra orquestada: reserva, cobro, confirmación y aviso, con compensación, cortacircuito y puerta de enlace.

## Requisitos

Python 3.11 o superior. El prototipo usa la biblioteca estándar.

Para regenerar el informe y la presentación:

```text
pip install -r requirements.txt
```

## Ejecutar

Desde esta carpeta:

```text
python -m unittest partitura.pruebas
python -m partitura
python -m partitura.servidor
```

La taquilla queda en http://127.0.0.1:8080

En la página se puede comprar, cambiar el modo de la pasarela (sana, rechazo, caída o fallo transitorio) y reiniciar la sala. La traza muestra los pasos de la saga.

## Contenedor

```text
docker build -t partitura .
docker run --rm -p 8080:8080 partitura
```

El proceso escucha en `0.0.0.0` y toma el puerto de la variable `PORT`. Así puede publicarse en un servicio de contenedores.

## Estructura

```text
partitura/modelo.py       orden y errores de negocio o de infraestructura
partitura/servicios.py    cartelera, aforo, pasarela y caja
partitura/patrones.py     saga, cortacircuito, reintento, bus y puerta
partitura/sistema.py      composición de los módulos
partitura/servidor.py     prototipo HTTP
partitura/escenarios.py   mediciones del informe
partitura/pruebas.py      invariantes de los patrones
docs/                     generadores del informe, la presentación y los UML
entrega/                  Informe DOCX y presentación PPTX
```

## Documentos

```text
python docs/generar_informe.py
python docs/generar_presentacion.py
```

El informe queda en `entrega/Informe_Orquestando_Codigos.docx`.

La presentación queda en `entrega/Presentacion_Orquestando_Codigos.pptx`. El guion para grabar está en las notas de cada diapositiva. Lo que aparece entre corchetes es una indicación de pantalla: no se lee en voz alta.

Antes de grabar la demostración, dejar corriendo `python -m partitura.servidor` y abrir http://127.0.0.1:8080. El video se sube a YouTube como **no listado**. En la portada del informe y de la presentación hay que completar los nombres del equipo.

## Subir el repositorio

Desde esta carpeta, con los archivos ya en git:

```text
git remote add origin <url-del-repositorio>
git branch -M main
git push -u origin main
```
