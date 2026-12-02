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

## Restablecer la verificación en dos pasos
<!-- Vista: admin-usuarios -->

### Preguntas frecuentes

- ¿Cómo restablezco el 2FA de un usuario?
- ¿Cómo reinicio el autenticador de una cuenta?
- ¿Qué hago si un usuario perdió su autenticador?

### Pasos

1. Abre **Panel de administración → Usuarios** y busca la cuenta.
2. Pulsa **Restablecer 2FA**, verifica el usuario en el diálogo y confirma. Se retiran sus autenticadores de códigos y se cierran sus sesiones de Keycloak y OpenPulse.
3. En el siguiente inicio de sesión, el usuario entra con su contraseña y configura un autenticador nuevo. Puedes revisar el evento en **Auditoría → Usuarios**.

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
2. Desmarca **IA externa** para bloquear Gemini. Desmarca **IA local** para bloquear el procesamiento con Whisper y el uso de Ollama cuando esté habilitado.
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

## Invitar a una persona a OpenPulse
<!-- Vista: admin-usuarios -->

### Preguntas frecuentes

- ¿Cómo agrego un usuario con su correo?
- ¿Dónde se reenvía una invitación pendiente?

### Pasos

1. En **Panel de administración → Usuarios → Invitar usuario**, escribe nombres, apellidos y correo. El portal asigna un usuario del tipo nombre.apellido y Keycloak genera el enlace de activación.
2. La persona abre el enlace, elige su contraseña y registra su autenticador. El enlace caduca a las 24 horas.
3. Si aparece **Envío pendiente**, la cuenta ya existe. Configura SMTP en la consola de Keycloak, abre el realm **openpulse** y entra en **Realm settings → Email**. Tras guardar y comprobar la conexión, busca la misma cuenta en OpenPulse y pulsa **Reenviar invitación**.

Si usas Gmail como remitente, indica `smtp.gmail.com`, puerto `587`, STARTTLS, autenticación y la dirección completa en **From** y **Username**. Usa una [contraseña de aplicación de Google](https://support.google.com/accounts/answer/185833?hl=es) en Keycloak.


## Filtrar usuarios y eliminar una invitación
<!-- Vista: admin-usuarios -->

### Preguntas frecuentes

- ¿Cómo separo las invitaciones de los usuarios del sistema?
- ¿Cómo elimino una invitación pendiente?

### Pasos

1. En **Panel de administración → Usuarios**, elige **Usuarios del sistema** o **Invitaciones**. Busca por nombre, usuario o correo, filtra por estado de acceso y elige un orden.
2. En **Invitaciones** también puedes filtrar por correo enviado o pendiente de envío. Una cuenta aparece entre los usuarios del sistema cuando completa el alta.
3. Pulsa **Eliminar invitación** y confirma el usuario. Se borrarán la invitación y la cuenta provisional, y el enlace de activación dejará de funcionar. Si la persona ya completó el alta, su cuenta se gestiona desde **Usuarios del sistema**.


## Cerrar sesiones de una cuenta
<!-- Vista: admin-usuarios -->

### Preguntas frecuentes

- ¿Cómo cierro las sesiones de otro usuario?
- ¿Cómo revoco una sesión sin suspender la cuenta?

### Pasos

1. En **Panel de administración → Usuarios → Usuarios del sistema**, busca la cuenta. La columna **Acceso** indica cuántas sesiones del portal están vigentes.
2. Pulsa **Gestionar → Cerrar sesiones** y confirma. OpenPulse retira sus sesiones y solicita el cierre a Keycloak. Una cuenta activa puede volver a iniciar sesión.
3. Revisa el resultado en **Auditoría → Usuarios**.


## Atender emergencias y controlar la privacidad
<!-- Vista: admin-configuracion -->

### Preguntas frecuentes

- ¿Cómo cierro el canal de emergencias?
- ¿Cómo activo el modo de privacidad?
- ¿Cómo recibo una llamada de emergencia?
- ¿Cómo respondo los mensajes de emergencia?
- ¿Qué comunicaciones puede atender la cuenta administradora?

### Pasos

1. Abre **Emergencias**. Esta cuenta puede recibir llamadas de voz en **1099** y responder a los miembros que le escriban desde ese apartado.
2. Para suspender la recepción de nuevas llamadas y mensajes, activa **Modo de privacidad** y pulsa **Guardar privacidad**.
3. Para reabrir el canal, desactiva la opción y guarda. Los miembros conservan sus comunicaciones habituales entre sí.
