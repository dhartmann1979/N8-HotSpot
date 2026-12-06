# 📘 N8 Hotspot – Paso a paso

<sub>Idioma: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · [🇳🇱 Nederlands](../nl/README.md) · [🇮🇹 Italiano](../it/README.md) · **🇪🇸 Español**</sub>

N8 Hotspot convierte una Raspberry Pi con placa módem en un hotspot DMR: servicio de radio propio, firmware de módem propio y una interfaz web. Esta guía le acompaña en los primeros pasos.

> 💡 Los números amarillos de las imágenes corresponden a los números del texto.

## Contenido

1. [Instalar](#1-instalar)
2. [Iniciar sesión](#2-iniciar-sesión)
3. [Establecer una contraseña propia](#3-establecer-una-contraseña-propia)
4. [Elegir el idioma](#4-elegir-el-idioma)
5. [Introducir la estación](#5-introducir-la-estación)
6. [Ajustar el módem](#6-ajustar-el-módem)
7. [Conectar con el servidor DMR](#7-conectar-con-el-servidor-dmr)
8. [Calibrar la frecuencia](#8-calibrar-la-frecuencia)
9. [Actualizar](#9-actualizar)
10. [El panel en vivo](#10-el-panel-en-vivo)
11. [Activar HTTPS](#11-activar-https)
12. [Configurar el Wi-Fi](#12-configurar-el-wi-fi)
13. [Radioaficionado o PMR446 y perfiles CPS](#13-radioaficionado-o-pmr446-y-perfiles-cps)

## 1. Instalar

Lo más sencillo es la imagen DietPi lista: grabarla en una tarjeta SD, insertarla en la Raspberry Pi y encender. O bien en una DietPi en marcha:

```bash
git clone https://github.com/dhartmann1979/N8-HotSpot
cd N8-HotSpot
sudo ./scripts/setup.sh
```

Después la interfaz está en `http://n8-hotspot.local` (o la dirección IP).

## 2. Iniciar sesión

<p align="center"><img src="../img/es/login.webp" alt="Iniciar sesión" width="70%"></p>

Haga clic en **🔐 Iniciar sesión** arriba a la derecha e inicie sesión en la ventana ① con el acceso de fábrica **n8schicht / n8schicht**. 👁 muestra la contraseña, «Mantener la sesión iniciada» evita iniciar sesión la próxima vez.

En un hotspot nuevo, el acceso de fábrica aparece en el recuadro ① de la ventana de inicio de sesión – un clic lo rellena. Desaparece en cuanto haya elegido su propia contraseña.

## 3. Establecer una contraseña propia

<p align="center"><img src="../img/es/password.webp" alt="Establecer una contraseña propia" width="70%"></p>

Mientras el acceso de fábrica esté activo, se abre **🔑 Mi cuenta** ① y no se puede cambiar ningún ajuste. Elija un nombre de usuario propio y una contraseña de al menos 8 caracteres – después el acceso de fábrica deja de funcionar.

## 4. Elegir el idioma

<p align="center"><img src="../img/es/lang.webp" alt="Elegir el idioma" width="70%"></p>

Arriba a la derecha, **🌐 ES ▾** ① abre el menú de idiomas ② con nueve idiomas. La elección se aplica al instante y a todas las interfaces N8 de este servidor. En la primera visita se usa el idioma del navegador.

## 5. Introducir la estación

<p align="center"><img src="../img/es/station.webp" alt="Introducir la estación" width="100%"></p>

En el área de administración, en **📡 Operación → ⚙️ Ajustes → 📻 Estación** ①, introduzca indicativo, ID DMR y ubicación ②. Dos cifras como sufijo del hotspot hacen único el ID del hotspot si tiene varios equipos.

## 6. Ajustar el módem

<p align="center"><img src="../img/es/modem.webp" alt="Ajustar el módem" width="100%"></p>

En **📡 Módem** ① elija la placa módem ② – esto rellena puerto, velocidad y simplex/dúplex. **Buscar el módem** encuentra el puerto por sí solo. Después introduzca las frecuencias de emisión y recepción; en simplex son iguales.

## 7. Conectar con el servidor DMR

<p align="center"><img src="../img/es/network.webp" alt="Conectar con el servidor DMR" width="100%"></p>

En **🛰️ Red DMR** ① elija el servidor de la lista ② (rellena nombre, dirección y puerto) e introduzca la contraseña – en la N8schicht su contraseña de FreeRadioID.net para el acceso completo.

## 8. Calibrar la frecuencia

<p align="center"><img src="../img/es/cal.webp" alt="Calibrar la frecuencia" width="100%"></p>

En **🎛️ Calibración** ① encuentra el desplazamiento de frecuencia de su módem ②: pulse **Iniciar**, transmita con su radio en la frecuencia del hotspot y pulse **🔎 Buscar automáticamente**, o mueva usted el desplazamiento con los botones hasta que el BER sea el más bajo (idealmente por debajo del 1 %). El hotspot sigue funcionando mientras tanto. Después **Guardar y terminar**.

## 9. Actualizar

<p align="center"><img src="../img/es/update.webp" alt="Actualizar" width="100%"></p>

En **🖥️ Sistema → ⬆️ Actualización** ① ve la versión instalada y si GitHub tiene una más reciente ②. **⬆️ Instalar la actualización ahora** la descarga, comprueba después la interfaz web y, si algo falla, restaura automáticamente la versión anterior. No hace falta contraseña.

## 10. El panel en vivo

<p align="center"><img src="../img/es/dash.webp" alt="Panel en vivo" width="100%"></p>

La vista en vivo está organizada como en el N8 Client: a la izquierda las **estaciones** ④, en el centro la **radio**, a la derecha los **eventos** ⑤ como un chat. **🎨** ① elige uno de los siete diseños de la radio, **🧩** ② la disposición (estándar, cabina, sala de control), y un clic en el título de la pantalla ③ cambia entre BER en vivo, S-meter, cascada y osciloscopio RSSI. Tu elección queda en tu navegador; el admin fija el valor por defecto para todos en **🎨 Apariencia**. En el móvil cambias arriba entre radio, estaciones y eventos.

## 11. Activar HTTPS

<p align="center"><img src="../img/es/https.webp" alt="HTTPS" width="100%"></p>

En **🌐 Red, puertos y dominios → 🔒 HTTPS** ① ves si la interfaz web cifrada está en marcha ② – en una instalación normal en `https://n8-hotspot.local`. El hotspot crea su propio certificado; el navegador pregunta una vez si confías en él. Compara la huella **SHA-256** ② con la del navegador. Después abre la página con `https://` y activa **Solo HTTPS** ③ – a partir de ahí todo va cifrado. Si tienes un dominio, instala a la derecha tu propio certificado.

## 12. Configurar el Wi-Fi

<p align="center"><img src="../img/es/wifi.webp" alt="Configurar el Wi-Fi" width="100%"></p>

En **🌐 Red, puertos y dominios → 📶 Wi-Fi** ① arriba ves a qué red está conectado ahora el hotspot ⑥. **🔍 Buscar redes** ② muestra todas las redes al alcance con señal, canal y cifrado. Pulsa **📶 Conectar** ③ junto a tu red, escribe la contraseña ④ y confirma con **📶 Conectar** ⑤. El hotspot guarda la red, se conecta y comprueba la conexión – si falla (p. ej. contraseña incorrecta), a más tardar en aprox. 1 minuto y medio restaura solo el ajuste anterior. Más abajo ordenas los **perfiles Wi-Fi** (gana el primero al alcance), fijas una **dirección IP fija** o el **código de país**.

## 13. Radioaficionado o PMR446 y perfiles CPS

<p align="center"><img src="../img/en/cps.webp" alt="Radioaficionado o PMR446 y perfiles CPS" width="100%"></p>

En **📟 CPS & modo de operación** elige el modo: **🎙️ Radioaficionado** ① – todo lo que puede el hardware – o **📻 PMR446** ② – solo los 16 canales DMR446, símplex, como máximo 500 mW. Freenet y FM analógica ③ no son posibles con este hardware; aparecen en gris con el motivo. En ④ ve la frecuencia, el canal y la potencia de la placa junto al límite. Más abajo elige canales de planes de frecuencias, carga la **RepeaterMap** (aviso si un repetidor usa su frecuencia) y guarda todos los ajustes como **perfil CPS** (`.n8cps`) – también para el N8 Image-Builder.

📖 Más (alemán): [CPS & Funkbetrieb](../../de/cps-funkbetrieb.md)

---

📖 Descripción detallada (alemán): [docs/de/installation.md](../../../docs/de/installation.md)
