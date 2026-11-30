# SON Técnico en Google Play: qué cargar en cada pantalla

Todo lo de esta carpeta se sube a **play.google.com/console**. Los textos están listos para copiar y pegar.

| Archivo | Dónde va |
|---|---|
| `SON-Tecnico-1.0.2.aab` | Pruebas → Prueba interna → Crear versión |
| `../../design/Logos/SON-icono-play-512.png` | Ficha de Play Store → Ícono de la app |
| `portada-1024x500.png` | Ficha de Play Store → Gráfico de funciones |
| `captura-1` a `captura-5` | Ficha de Play Store → Capturas de pantalla del teléfono |

---

## 1. Antes de empezar (lo hacés vos)

1. **Cuenta de desarrollador**: play.google.com/console → cuenta **personal** → pagar 25 USD → verificar identidad (DNI) y teléfono. La verificación puede tardar de horas a un par de días.
2. **Crear la app**: "Crear app" → Nombre `SON Técnico` → Idioma `Español (Latinoamérica) – es-419` → App → Gratis → aceptar las declaraciones.
3. **Usuario técnico para la revisión de Google**: en el panel de SON (Técnicos → nuevo) creá un técnico, por ejemplo "Revisión Google Play", con un correo y una contraseña que elijas, y asignale una orden de prueba para que tenga algo que ver. Ese correo y esa contraseña van en "Acceso a la app" (punto 3.3). El usuario de prueba del README es de administración y **no entra a la app del técnico**.
4. **Guardá una copia de la clave de firma**: `C:\Users\franc\son-tecnico-upload.jks` y `src\son_tecnico\android\key.properties` (tiene las contraseñas). Copialas a un pendrive o a Drive. Sin esa clave no se pueden subir versiones nuevas sin un trámite con Google.

---

## 2. Ficha de Play Store (Hacer crecer → Presencia en Play Store → Ficha principal)

**Nombre de la app** (máx. 30)
```
SON Técnico
```

**Descripción breve** (máx. 80)
```
Órdenes, checklist, fotos y firmas de cada visita, desde el celular.
```

**Descripción completa** (máx. 4000)
```
SON Técnico es la app de campo de SON, la plataforma de gestión operativa para empresas de higiene, seguridad y medio ambiente.

Cada técnico ve su jornada al abrir la app: las visitas asignadas, las pendientes y las completadas, ordenadas por cercanía desde donde está.

En cada visita:
• Orden de trabajo con dirección, rango horario y acceso directo a Google Maps.
• Check-in con GPS que registra la llegada al lugar.
• Checklist de tareas del cliente, ya cargado para cada mes.
• Fotos de evidencia desde la cámara.
• Observaciones, vencimientos y pedidos para presupuestar.
• Firma del técnico y firma y sello del cliente en la pantalla.
• Gastos y kilometraje del vehículo, con foto del ticket.

Al finalizar, SON arma el informe en PDF con las fotos y las firmas, lo guarda en la carpeta del cliente y se lo envía. Si no hay señal, la app guarda todo y lo envía sola cuando vuelve la conexión.

La app es para técnicos de empresas que usan SON: las cuentas las crea el administrador desde el panel web.
```

**Ícono**: `design/Logos/SON-icono-play-512.png`
**Gráfico de funciones**: `portada-1024x500.png`
**Capturas del teléfono**: `captura-1-jornada.png` … `captura-5-firmas.png` (en ese orden)

**Categoría** (Configuración de la tienda): App → **Empresa**
**Correo de contacto**: `sonoperationn@gmail.com`
**Sitio web**: `https://sonoperation.com`

---

## 3. Contenido de la app (Política → Contenido de la app)

### 3.1 Política de privacidad
```
https://sonoperation.com/privacidad/
```

### 3.2 Anuncios
**No**, la app no contiene anuncios.

### 3.3 Acceso a la app
"Todas o algunas funciones están restringidas" → Agregar instrucciones:
- Nombre: `Técnico de prueba`
- Usuario: *(el correo del técnico que creaste en el punto 1.3)*
- Contraseña: *(la que elegiste)*
- Instrucciones:
```
Iniciar sesión con el usuario y la contraseña indicados. En "Inicio" aparece la jornada con una orden asignada: tocarla y luego "Iniciar trabajo" para ver el checklist, las fotos, las notas y las firmas.
```

### 3.4 Clasificación de contenido
Correo: `sonoperationn@gmail.com` → Categoría: **Todas las demás apps** (utilidad, productividad, comunicación u otras).
- Violencia, sangre, sexo, lenguaje vulgar, drogas, alcohol, tabaco: **No** a todo.
- Apuestas o simulación de apuestas: **No**.
- ¿Los usuarios pueden interactuar o intercambiar contenido entre sí? **No**.
- ¿Comparte la ubicación física del usuario con otros usuarios? **Sí** (el administrador de la empresa ve la ubicación del técnico durante la jornada).
- ¿Permite comprar productos digitales? **No**.

### 3.5 Público objetivo
**18 años o más**. No está dirigida a niños.

### 3.6 Apps de noticias / salud / finanzas / gobierno
**No** en todas.

### 3.7 ID de publicidad
**No**, la app no usa el ID de publicidad.

### 3.8 Seguridad de los datos
- ¿Recopila o comparte datos del usuario? **Sí** (recopila; **no comparte** con terceros).
- ¿Los datos se encriptan en tránsito? **Sí** (HTTPS).
- ¿Se puede pedir que se borren los datos? **Sí**: por correo a `sonoperationn@gmail.com`.

| Tipo de dato | Recopilado | Compartido | ¿Opcional? | Para qué |
|---|---|---|---|---|
| Ubicación → **Ubicación precisa** | Sí | No | No | Funcionalidad de la app (check-in y recorrido) |
| Información personal → **Nombre** | Sí | No | No | Funcionalidad de la app, administración de la cuenta |
| Información personal → **Dirección de correo** | Sí | No | No | Administración de la cuenta |
| Fotos y videos → **Fotos** | Sí | No | No | Funcionalidad de la app (evidencia del trabajo) |
| Contenido de la app → **Otro contenido generado por el usuario** (firmas, observaciones, gastos) | Sí | No | No | Funcionalidad de la app |

Para cada uno: se procesa de forma **no efímera**, y **es obligatorio** para usar la app.

### 3.9 Permisos sensibles
La app usa ubicación **solo mientras está abierta** (no en segundo plano) y la cámara. No hace falta ninguna declaración extra.

---

## 4. Subir la app a prueba interna (para el jueves)

1. **Pruebas → Prueba interna → Testers**: crear una lista ("Equipo SON") y cargar los correos de Gmail de quienes la van a instalar (técnicos, profesores, vos). Hasta 100.
2. **Pruebas → Prueba interna → Crear versión**:
   - "Firma de apps de Google Play": **Continuar** (Google guarda la clave final; vos firmás con la tuya de subida).
   - Subir `SON-Tecnico-1.0.2.aab`.
   - Nombre de la versión: `1.0.2`
   - Notas de la versión:
     ```
     <es-419>
     Primera versión de SON Técnico: jornada, órdenes, checklist, fotos, notas y firmas.
     </es-419>
     ```
   - **Revisar versión → Lanzar en prueba interna**.
3. En **Testers** copiá el **enlace para unirse** y mandáselo a los testers. Lo abren desde el celular con ese Gmail, aceptan y la instalan desde Google Play.

La prueba interna suele estar disponible en minutos u horas. La primera vez puede tardar un poco más mientras Google revisa la cuenta.

## 5. Para publicarla abierta a todos (después del jueves)

En cuentas personales nuevas Google pide antes una **prueba cerrada con al menos 12 testers durante 14 días seguidos** (Pruebas → Prueba cerrada). Conviene arrancarla hoy mismo con el mismo `.aab`: crear la versión en "Prueba cerrada", cargar los 12 correos y pedirles que se unan y la mantengan instalada. Pasados los 14 días aparece **"Solicitar acceso a producción"** en el Panel.
