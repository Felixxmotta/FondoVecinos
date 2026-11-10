# 📘 MANUAL DE USO: ASISTENTE DE ABONOS A CAPITAL
## Fondo de Ahorro "Amigos de la Mesa" (Fondo de Vecinos)

> **Módulo:** Asistente y Simulador de Abonos a Capital / Abonos Extraordinarios  
> **Versión del Sistema:** 2.1 — Sistema Francés Dinámico  
> **Plataforma:** Google Sheets & Dashboard Railway  
> **Destinatarios:** Tesorero, Administrador y Comité de Crédito  

---

## 🎯 1. ¿QUÉ ES Y PARA QUÉ SIRVE ESTA PESTAÑA?

En los créditos convencionales bajo el **Sistema Francés**, la cuota mensual se compone de dos partes:
1. **Intereses:** El costo del dinero calculado exclusivamente sobre el saldo pendiente real del mes.
2. **Abono a Capital:** La porción que reduce efectivamente la deuda.

Cuando un socio o tercero decide **pagar más dinero de su cuota mensual acordada**, ese excedente **debe entrar directo a reducir el capital vivo de la deuda**, no a pagar intereses adelantados.

La pestaña **`ABONOS A CAPITAL`** (o `ABONOS EXTRAORDINARIOS`) es una herramienta de simulación matemática y ejecución contable que:
* Realiza el recálculo exacto del crédito en tiempo real.
* Ofrece de inmediato al cliente dos opciones financieras justas y transparentes (**Reducir Plazo** vs **Reducir Cuota**).
* Redacta un mensaje listo para copiar y enviar por WhatsApp con los números exactos.
* Con **un solo clic**, reestructura el crédito en la hoja `FLUJO PRESTAMOS` y reconstruye la tabla en `AMORTIZACIONES` sin descuadrar fórmulas ni duplicar pagos.

---

## ⚙️ 2. ¿QUÉ HACE INTERNAMENTE EL SISTEMA? (LÓGICA Y MATEMÁTICA)

Cuando introduces los datos del abono, el motor en Google Apps Script ejecuta el siguiente flujo matemático:

```
[Pago Extraordinario del Cliente (C19)]
                │
                ▼
   1. Deduce el interés causado de esa cuota (Saldo Anterior × Tasa)
                │
                ▼
   2. Todo el excedente se resta directo del Capital Pendiente
                │
                ├───────────────────────────────────────────────┐
                ▼                                               ▼
       🅰️ OPCIÓN A: REDUCIR PLAZO                      🅱️ OPCIÓN B: REDUCIR CUOTA
   • Mantiene la cuota mensual intacta.             • Mantiene los meses faltantes.
   • El crédito se paga en menos meses.             • Recalcula la cuota fija mensual hacia abajo:
   • Mayor ahorro total en intereses.                 Cuota = [Saldo × i] / [1 - (1+i)^(-n)]
                                                    • Aporta liquidez mensual al deudor.
                │                                               │
                └───────────────────────┬───────────────────────┘
                                        ▼
                   [Generación de Mensaje de WhatsApp en E14]
                                        │
                                        ▼
             [Clic en: Menú ⚡ Fondo Vecinos → Aplicar Abono]
                                        │
                ├───────────────────────┴───────────────────────┐
                ▼                                               ▼
      ACTUALIZA 'FLUJO PRESTAMOS'                   RECONSTRUYE 'AMORTIZACIONES'
  • Col F: Nuevo Plazo                          • Fila del abono destacada con estilo visual.
  • Col G: Nueva Cuota                          • Historial previo intacto.
  • Col H: Nuevo Interés Total                  • Nuevas filas proyectadas hasta Saldo $0.
  • Col I: Nuevo Total a Pagar
  • Col J: Nuevo Acumulado de Abonos
  (Con protección contra doble conteo)
```

### Protección contra "Doble Conteo"
Si el tesorero ya había sumado manualmente el pago en la columna J (*Abonos*) de `FLUJO PRESTAMOS` antes de entrar al asistente, el algoritmo lo detecta y **evita volver a sumar el valor**, garantizando que el saldo pendiente no sufra alteraciones erróneas.

---

## 🖥️ 3. ESTRUCTURA VISUAL DE LA PESTAÑA

La pestaña está organizada en 4 bloques claramente identificados:

| Bloque | Rango de Celdas | Descripción | ¿Se edita? |
|---|---|---|---|
| **1. Datos del Crédito Actual** | `B5:C15` | Carga automática de Socio, Tipo, Monto, Tasa, Plazo, Cuota y Saldo. | 🟡 Solo celda **C6** (ID) |
| **2. Registrar Pago Extraordinario** | `B17:C21` | Cuota, Monto pagado, Fecha y Opción elegida. | 🟢 **Sí, celdas C18, C19, C20, C21** |
| **3. Tarjetas Comparativas A y B** | `E5:I11` | Comparativa en vivo de ahorro en dinero y tiempo para ambas opciones. | 🔴 No (Cálculo automático) |
| **4. Mensaje para WhatsApp** | `E13:I21` | Texto generado listo para copiar y enviar al cliente. | 📋 Solo copiar |

---

## 📝 4. PASO A PASO: CÓMO USAR EL ASISTENTE (GUÍA OPERATIVA)

### PASO 1: Ingresar o abrir la pestaña
1. En tu documento de Google Sheets, abre la pestaña **`ABONOS A CAPITAL`** (o `ABONOS EXTRAORDINARIOS`).
2. *(Opcional)* Si por alguna razón la pestaña no estuviera visible o fue borrada accidentalmente, puedes ir al menú superior:
   👉 **`⚡ Fondo Vecinos` → `💳 Abrir / Crear Asistente Abonos a Capital`**  
   *(El sistema creará la pestaña con su formato profesional, fórmulas y listas desplegables en 2 segundos)*.

---

### PASO 2: Seleccionar el Crédito a abonar
1. Ve a la celda **C6** (casilla amarilla destacada).
2. Haz clic en la flecha del menú desplegable y **selecciona el ID del crédito** (o escribe el número directamente, por ejemplo: `8`).
3. Al instante verás cómo se completan los datos del socio:
   * Nombre del titular y tipo (Socio o Tercero).
   * Monto original prestado y tasa mensual pactada.
   * Cuota fija actual y saldo pendiente a la fecha.

---

### PASO 3: Registrar los datos del pago
Dirígete a la sección **"💳 2. REGISTRAR PAGO EXTRAORDINARIO"**:

* **Celda C18 (Número de Cuota):** Digita en cuál cuota se está efectuando el abono (por ejemplo, si pagó la cuota número 2 con abono extra, escribe `2`).
* **Celda C19 (Valor TOTAL Pagado):** Digita la suma total que transfirió o entregó el socio (Cuota habitual + el valor adicional a capital).  
  *Ejemplo: Si la cuota era de $250.000 y el socio pagó $600.000 en total, digita `600000`.*
* **Celda C20 (Fecha del Pago):** Verifica o cambia la fecha en formato `DD/MM/AAAA`. Por defecto el sistema pondrá la fecha de hoy.

---

### PASO 4: Analizar la simulación y consultar al cliente
Al digitar el valor en C19, las tarjetas comparativas se actualizarán de forma inmediata:

* **🅰️ Tarjeta Azul (Escenario A - Reducir Plazo):**
  * Te muestra cuántos meses totales durará ahora el crédito.
  * Cuántos meses de deuda se ahorra el cliente.
  * La cifra exacta de dinero que **se ahorra en intereses**.
* **🅱️ Tarjeta Verde (Escenario B - Reducir Cuota):**
  * Te muestra la nueva cuota mensual reducida que pagará de aquí en adelante.
  * Cuánto se ahorra mes a mes en su bolsillo.
  * La cifra exacta de dinero que **se ahorra en intereses**.

#### 📲 Enviar la propuesta por WhatsApp:
1. Ve a la casilla grande **"📢 MENSAJE DE PROPUESTA PARA WHATSAPP"** (celda **E14**).
2. Haz doble clic o selecciona el texto completo.
3. Cópialo (`Ctrl + C`) y pégalo directamente en el chat de WhatsApp del cliente.
4. El mensaje ya incluye el saludo con su nombre, el detalle de las 2 opciones y la pregunta final para que decida.

---

### PASO 5: Registrar la decisión del cliente
Una vez el socio o tercero te responda cuál alternativa prefiere:
1. Ve a la celda **C21** (*Opción Elegida por el Cliente*).
2. Abre la lista desplegable y selecciona una de las dos:
   * `Opción A: Reducir Plazo (Mantener Cuota)`
   * `Opción B: Reducir Cuota (Mantener Plazo)`

---

### PASO 6: Aplicar formalmente el abono al sistema
Para que los cambios se asienten en la contabilidad oficial:
1. Ve al menú superior de Google Sheets:
   👉 **`⚡ Fondo Vecinos` → `🚀 Aplicar Abono a Capital (Desde Asistente)`**
2. Aparecerá en tu pantalla una ventana de confirmación detallada con:
   * Nombre del cliente e ID.
   * Cuota aplicada y valor total cancelado.
   * Abono neto a capital y nuevo saldo de deuda.
   * Ahorro total en intereses y nuevo plazo o cuota resultante.
3. Lee con atención y haz clic en **"SÍ"**.
4. Saldrá una ventana verde de confirmación: **`✅ ¡Abono Extraordinario Aplicado con Éxito!`**.

---

## 🔄 5. ¿QUÉ SUCEDE EN EL SISTEMA TRAS APLICAR EL ABONO?

Todo el ecosistema se actualiza de manera automática y en cadena:

1. **En la pestaña `FLUJO PRESTAMOS`:**
   * La fila correspondiente al crédito actualiza su plazo (columna F), su cuota (columna G), el nuevo total de intereses a ganar (columna H) y el nuevo total a pagar (columna I).
   * La columna J (*Abonos*) registra el pago acumulado actualizado.
   * El saldo pendiente (columna K) baja al valor exacto restante.
   * Si el saldo restante llega a $0 o menos de $5 pesos, el crédito pasa automáticamente a estado **"Cancelado"**.
2. **En la pestaña `AMORTIZACIONES`:**
   * Se reconstruye la tabla de amortización completa para ese crédito.
   * La cuota donde se realizó el pago extraordinario queda resaltada para auditoría contable.
   * Las filas subsiguientes reflejan los nuevos saldos y fechas proyectadas.
3. **En el Dashboard Web de Railway:**
   * Al refrescar la página (o presionar el botón *"🔄 Actualizar Datos"* en la barra lateral), la ficha del participante y su tabla de amortización mostrarán de inmediato la nueva realidad del crédito.

---

## ⚠️ 6. REGLAS DE ORO Y PRECAUCIONES PARA EL OPERADOR

| Elemento | Regla de Oro | Razón |
|---|---|---|
| **Celdas C6, C18, C19, C20, C21** | 🟢 **Son las únicas celdas que debes editar** en la pestaña. | Tienen fondo amarillo/azul para guiarte visualmente. |
| **Celdas de la columna B y C7:C15** | 🔴 **No las borres ni las modifiques manualmente.** | Contienen fórmulas automáticas de búsqueda (`VLOOKUP`) para cargar los datos del crédito. |
| **Pestaña `AMORTIZACIONES`** | 🔴 **No intentes editar las cuotas a mano allí.** | Se sobrescribirán automáticamente cuando el asistente o el liquidador recalculen tablas. |
| **Valor pagado en C19** | ⚠️ **Debe ser mayor a la cuota mensual ordinaria.** | Si el cliente solo está pagando su cuota habitual sin excedente a capital, regístralo directamente en la columna J de `FLUJO PRESTAMOS`, no como abono extraordinario. |
| **Reversión de errores** | 💡 **Si aplicaste una opción por error:** | Puedes restaurar la fila de `FLUJO PRESTAMOS` con el historial de versiones de Drive (`Ctrl + Z` o *Archivo → Historial de versiones*) o volver a simular con los valores originales. |

---

*Manual elaborado para el Fondo de Ahorro Amigos de la Mesa (Fondo de Vecinos). Gestión Financiera Transparente © 2026.*
