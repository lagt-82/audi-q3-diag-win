# Audi Q3 (8U, 2013) — Diagnosis, Long Coding y Adaptaciones UDS (Windows)

Herramienta portátil de escritorio para **Windows 10 / Windows 11 (64 bits)** diseñada específicamente para la plataforma **PQ35 / Audi Q3 (8U, 2013)** sobre bus **CAN 500 kbps (ISO 15765-4 / ISO-TP)**.

---

## 1. Descarga Directa (Windows 10 / 11)

* **Ejecutable portátil (`AudiQ3_DiagCoding.exe`):**  
  [Descargar última versión compilada (GitHub Releases)](https://github.com/lagt-82/audi-q3-diag-win/releases/latest/download/AudiQ3_DiagCoding.exe)

*No requiere instalar Python ni librerías adicionales. Si la primera vez aparece el aviso de Windows Defender SmartScreen ("Windows protegió su PC"), pulsa **Más información → Ejecutar de todas formas**.*

---

## 2. Requisitos de Hardware y Preparación del Vehículo

* **Cable USB OBD2 recomendado:** Interfaz compatible con **ISO 15765-4 (CAN 500 kbps)** y tramas largas ISO-TP, como **vLinker FS USB**, **OBDLink EX** o **OBDLink SX**.
  * *Nota:* Evita clones ELM327 genéricos baratos, ya que cortan las tramas largas de *Long Coding* (`DID 0x0600`).
* **Preparación del Audi Q3 (8U, 2013):**
  1. Puerta del conductor cerrada y freno de estacionamiento puesto.
  2. Consumidores eléctricos apagados (clima en OFF, luces en `0`, luneta térmica apagada).
  3. **Contacto dado (Posición II)** con el motor apagado (si la sesión dura más de 15 minutos, conecta un mantenedor de batería o arranca al ralentí tras guardar los backups).

---

## 3. Conexión Inicial Paso a Paso

1. Conecta el cable USB OBD2 al puerto diagnóstico del Audi Q3 (bajo el salpicadero, a la izquierda de los pedales) y al puerto USB del portátil.
2. Verifica en el **Administrador de dispositivos** de Windows (*Puertos COM y LPT*) el número de puerto asignado (ej. `COM3` o `COM4`).
3. Ejecuta **`AudiQ3_DiagCoding.exe`**, selecciona tu puerto **`COMx`** en la barra superior y pulsa **Conectar al Audi Q3**.
4. Comprueba que aparece el número de bastidor (**`VIN: WAUZZZ8U...`**) en verde en la parte superior.

---

## 4. Funciones Incluidas por Pestaña

### Pestaña 1: Diagnosis y Averías
* Escaneo secuencial de las **9 centralitas principales**: `01 Motor`, `03 ABS/ESP`, `08 Climatronic`, `09 Central Eléctrica (BCM)`, `10 Park Assist`, `17 Cuadro de Instrumentos`, `19 Gateway CAN`, `52 Puerta Acompañante` y `5F Infotainment`.
* Lectura de códigos de avería (**DTCs UDS `0x19`**) y borrado general (**UDS `0x14`**).

### Pestaña 2: Coding Rápido Q3 8U (Funciones Ocultas de Serie)
1. Pulsa primero **Leer estado actual desde el Audi Q3**.
2. Marca o desmarca las opciones deseadas y pulsa **Guardar Backup Automático y Aplicar Codificaciones**:

| Módulo | Función | Descripción |
| :--- | :--- | :--- |
| **17 - Cuadro** | Barrido de agujas (*Needle Sweep*) | Recorrido completo de agujas RPM/velocidad al dar contacto. |
| **17 - Cuadro** | *Lap Timer* + Temp. Aceite | Cronómetro deportivo y temperatura de aceite motor en el FIS. |
| **17 - Cuadro** | Desactivar pitido cinturón | Elimina el aviso acústico continuo manteniendo el testigo visual. |
| **09 - BCM** | *Cornering Lights* | Enciende el antiniebla del lado del giro por debajo de 40 km/h. |
| **09 - BCM** | Atenuación DRL con intermitente | Reduce el brillo de la tira LED diurna del lado que parpadea. |
| **09 - BCM** | Pilotos traseros con DRL | Mantiene encendidos los pilotos LED traseros con la luz diurna. |
| **09 - BCM** | Parpadeo de freno en emergencia | Parpadeo rápido de luces de freno en frenadas bruscas (`>60 km/h`). |
| **09 - BCM** | Auto *Warning* tras frenada brusca | Enciende los 4 intermitentes al detenerse tras frenada crítica. |
| **09 - BCM** | Pitido acústico al cerrar | Confirmación sonora breve al bloquear puertas con mando. |
| **09 - BCM** | Cierre por lluvia (*Rain Closing*) | Cierra ventanillas y techo si llueve con el coche cerrado. |
| **09 - BCM** | Inhibición limpia trasero en `R` | Evita que el limpia trasero barra en seco al poner marcha atrás. |
| **52 - Puerta** | Bajada espejo derecho en `R` | Inclina el retrovisor derecho hacia el bordillo (selector en `R`). |
| **10 - Parking** | Vista óptica OPS trasera | Muestra el gráfico del Q3 y distancias en pantalla central. |

### Pestaña 3: Adaptaciones UDS
* **Menú Oculto Verde MMI (`5F` — DID `0x0506`):** Activa el *Green Engineering Menu* (se accede pulsando **`CAR + MENU`** durante 5 segundos).
* **Intermitentes Confort (`09` — DID `0x051F`):** Configura los destellos con pulsación leve en **3, 4 o 5 ciclos**.
* **Asistente de Arranque en Pendiente (`03` — DID `0x053A`):** Ajusta la retención del *Hill Hold* (*Normal*, *Temprano* o *Tardío*).

### Pestaña 4: Editor Hexadecimal y Backups
* Lectura y escritura directa de cadenas hexadecimales (`DID 0x0600`).
* **Copia de seguridad automática:** Antes de escribir cualquier cambio, guarda un respaldo JSON fechado en `backups/<VIN>/` para restaurar la configuración original de fábrica en cualquier momento.

---

## 5. Reglas de Seguridad
* Conserva siempre la carpeta `backups` junto a `AudiQ3_DiagCoding.exe`.
* Aplica cambios de un módulo en un módulo y retira la llave del contacto durante **15 segundos** tras modificar el cuadro (`17`) o la central eléctrica (`09`).
* No desconectes el cable USB ni quites el contacto mientras se ejecuta una escritura (`0x2E`).
