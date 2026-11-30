# Guía de administración de OpenPulse

OpenPulse usa esta guía para sugerir procedimientos a la cuenta administradora. Los pasos describen los controles del panel y se ejecutan manualmente.

## Revisar el estado de los servicios
<!-- Vista: admin-resumen -->

### Preguntas frecuentes

- ¿Cómo reviso si un servicio está caído?
- ¿Qué puedo ver en el panel de administración?
- ¿Dónde consulto las sesiones activas del portal?
- ¿Cómo actualizo el estado de los servicios en el panel?

### Pasos

1. Entra en **Panel de administración → Vista general**.
2. Revisa los indicadores de sesiones, eventos y servicios disponibles.
3. En **Estado de los servicios**, pulsa **Actualizar**. Si un servicio sigue apareciendo sin respuesta, revisa cuándo cambió su estado en **Auditoría → Servicios**.

## Suspender o reactivar una cuenta
<!-- Vista: admin-usuarios -->

### Preguntas frecuentes

- ¿Cómo suspendo o reactivo una cuenta?
- ¿Cómo bloqueo a un usuario?
- ¿Cómo reactivo una cuenta suspendida?
- ¿Cómo busco un usuario en Keycloak desde el portal?
- ¿Cómo revoco la sesión de un usuario suspendido?
- ¿Cómo baneo a un usuario?

### Pasos

1. Ve a **Panel de administración → Usuarios**, escribe el nombre o usuario y pulsa **Buscar**.
2. Pulsa **Suspender** para bloquear la cuenta en Keycloak y retirar sus sesiones del portal. Revisa el nombre y confirma en la ventana.
3. Para restablecer el acceso, pulsa **Reactivar** y confirma. La cuenta administradora está protegida en este panel.

## Cambiar el tiempo máximo de sesión
<!-- Vista: admin-configuracion -->

### Preguntas frecuentes

- ¿Cómo cambio el tiempo máximo de sesión?
- ¿Cómo fijo el límite de sesión en 45 minutos?
- ¿Cómo fijo el límite de sesión en 145 minutos?
- ¿Cómo acorto las sesiones abiertas?
- ¿Cómo establezco la duración máxima de las sesiones?

### Pasos

1. Ve a **Panel de administración → Configuración**.
2. En **Tiempo máximo de sesión**, escribe un entero entre **5 y 480**. El límite se mide desde el inicio de sesión.
3. Pulsa **Guardar configuración**. Si reduces el tiempo, el portal también acorta las sesiones que ya estaban abiertas.

## Habilitar o deshabilitar los modelos de IA
<!-- Vista: admin-configuracion -->

### Preguntas frecuentes

- ¿Cómo deshabilito Gemini para el equipo?
- ¿Cómo apago la IA externa como administrador?
- ¿Cómo desactivo la IA externa?
- ¿Cómo vuelvo a habilitar la IA externa?
- ¿Cómo apago Ollama para todos?
- ¿Cómo desactivo la IA local?
- ¿Cómo desactivo los modelos de IA del portal?

### Pasos

1. Abre **Panel de administración → Configuración**.
2. Desmarca **IA externa** para bloquear Gemini. Desmarca **IA local** para detener el uso de Ollama en el asistente y la generación de actas.
3. Pulsa **Guardar configuración**. El chat indica cuál está deshabilitada. Las respuestas de la guía siguen disponibles.

## Descargar el CSV de auditoría
<!-- Vista: admin-auditoria -->

### Preguntas frecuentes

- ¿Cómo descargo el CSV de auditoría?
- ¿Dónde descargo los registros de auditoría?
- ¿Cuánto tiempo se conservan los logs?
- ¿Cómo exporto logs de los últimos seis meses?
- ¿Quién puede ver la auditoría?

### Pasos

1. Ve a **Panel de administración → Auditoría**.
2. Selecciona **Desde** y **Hasta** en UTC dentro de los últimos seis meses. Si necesitas acotar el resultado, elige categoría o texto y pulsa **Filtrar**.
3. Pulsa **Descargar CSV**. La descarga usa el intervalo y los filtros elegidos. El registro del portal conserva hasta seis meses calendario.

## Investigar accesos rechazados y cambios
<!-- Vista: admin-auditoria -->

### Preguntas frecuentes

- ¿Dónde reviso los intentos de acceso rechazados?
- ¿Cómo veo quién suspendió una cuenta?
- ¿Dónde veo los cambios de configuración?
- ¿Cómo reviso qué modelo de IA se usó?
- ¿Cómo busco el historial de fallos de un servicio?

### Pasos

1. Abre **Panel de administración → Auditoría** y elige el periodo.
2. Filtra por **Acceso**, **Usuarios**, **Configuración**, **IA** o **Servicios**, según lo que quieras investigar.
3. Pulsa **Filtrar** y revisa la hora UTC, el evento, el actor y el resultado. Si necesitas conservar la selección, pulsa **Descargar CSV**.
