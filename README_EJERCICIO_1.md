# Ejercicio 1 — Sistema de notificaciones

[Volver al índice del repo](README.md)

**Código principal:** `ejercicio_1_notificaciones.py`  
**Demo opcional:** `server/main.py`, `server/db.py`, `server/real_channels.py` (FastAPI + SQLite + SMTP/Twilio reales si configuras `.env`).

---

## Lo que pedía el PDF

Canales (email, SMS, push) con `send`, el usuario puede tener canales apagados, un servicio que recorre canales y aplica **filtros enchufables**, y que si un canal revienta los demás sigan. Bonus: horas quietas respetando **zona horaria**.

## Por qué esta jerarquía y no un solo “NotificationManager” gigante

En la práctica me separa tres mundos que cambian por razones distintas: **cómo** se manda el mensaje (SMTP, Twilio, un stub), **si** se puede mandar (reglas de negocio y preferencias), y **en qué orden** se recorre todo eso. Si mezclo eso en una clase, cada regla nueva es tocar el mismo archivo y romper el abierto/cerrado. Con `NotificationChannel` + `NotificationFilter` + `NotificationService`, agregar un filtro nuevo es una clase que implementa `allows` y listo: el `notify` no se entera del detalle.

## Qué dos filtros elegimos y por qué nos sirven en la vida real

1. **`ChannelMustBeOnFilter`** — Si el usuario (o el cliente en BD) tiene SMS desactivado, no tiene sentido ni siquiera llamar a Twilio. Es el “respeto explícito al opt-out”.
2. **`QuietHoursFilter`** — El enunciado hablaba de no molestar de noche; nosotros usamos el tramo **22:00–08:00** en la hora **local** del usuario con `zoneinfo` (stdlib, sin `pytz`). Es el mismo problema que “no SMS a las 2 am en Madrid aunque el servidor esté en UTC”.

En el servidor además dejamos las horas **configurables por `.env`** (`SMS_QUIET_HOURS_ENABLED`, `SMS_QUIET_START_HOUR`, `SMS_QUIET_END_HOUR`) para no pelear con el reloj mientras desarrollamos, y en el front un checkbox **“Sin restricción horaria (pruebas)”** que manda `sin_restriccion_horaria: true` y salta el filtro solo en ese envío.

## Manejo de errores: qué pasa si Twilio falla y el correo no

En `NotificationService.notify` cada `send` va en un `try/except`. Si un canal lanza, logueamos y **seguimos con el siguiente**. En la demo, los canales reales (`SmtpEmailChannel`, `TwilioSmsChannel`) pueden dejar detalle en la respuesta; el objetivo del ejercicio es no tumbar el lote entero por un proveedor mal.

## Con más tiempo, qué haría distinto

Yo personalmente aplicaria reintentos con backoff por canal, métricas, tests con reloj inyectado en `QuietHoursFilter`, y una cola asíncrona si el volumen fuera muy muy alto. El modelo del PDF ya lo cumplimos en Python; la demo SQLite es capa extra para ver histórico por cliente.

## Cómo lo probamos en serio (casos reales)

1. **Variables en `server/.env`:** SMTP (Gmail con contraseña de aplicación) y Twilio (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`). Sin eso, el sistema sigue funcionando pero el email/SMS van por canales **simulados** que solo dejan traza en la respuesta.
2. **Clientes en la tabla:** nombre, email, móvil en formato colombiano (`+57…` normalizado desde la BD), zona horaria por fila. Los toggles de Email / SMS / Push por cliente son los que alimentan `channels_on`.
3. **SMS que llegó al celular:** en las pruebas reales vimos en la consola de Twilio mensajes **Outgoing API** con estado **Delivered** hacia números `+57…`; eso confirma que el backend llamó a la API de Twilio y el operador devolvió acuse de entrega (trial de Twilio a veces solo deja números verificados pues por lo que no pague el servicio para empresas).
4. **Horas quietas:** si probabas de noche sin marcar el checkbox de prueba, el SMS podía quedar **filtrado** aunque Twilio estuviera bien; con el checkbox o con `SMS_QUIET_HOURS_ENABLED=false` se evita esa confusión.

Para inspeccionar configuración sin mirar código: `GET http://127.0.0.1:8000/api/ex1/providers` (SMTP/Twilio listos, rutas de `.env`, y bloque `sms_quiet_hours`).

## Tabla rápida (requisito → código)

| Requisito | Dónde está |
|-----------|------------|
| Canales + `send` + habilitado por usuario | `ejercicio_1_notificaciones.py` |
| `NotificationService` + filtros plug-in | Mismo archivo |
| Quiet hours + timezone | `QuietHoursFilter` con `ZoneInfo` |
| Un canal falla, siguen los demás | `try/except` en el bucle de `notify` |
| Demo real + SQLite | `server/main.py`, `server/db.py`, `server/real_channels.py` |

## Cómo ejecutar solo este ejercicio

```bash
python ejercicio_1_notificaciones.py
```

La demo web del ej. 1 arranca con el API y el front; instrucciones en [README.md](README.md#cómo-ejecutar).

## En la sesión en vivo

Lleva localizados: `NotificationService.notify`, `QuietHoursFilter._quiet_now`, `ChannelMustBeOnFilter`. Si piden un caso real: envío con Twilio en estado **Delivered** y toggles de canal en la tabla de clientes.

**Importante:** las credenciales SMTP/Twilio van solo en `server/.env` (local, ignorado por Git). Para un ejemplo sin secretos reales usá `server/.env.example`; **no pegues contraseñas ni tokens en README ni en commits.**