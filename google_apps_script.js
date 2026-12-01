/**
 * AUTOMATIZACIÓN FONDO DE VECINOS - SCRIPT GOOGLE SHEETS
 * 
 * Novedades:
 * 1. Columna K ("Saldo Pendiente"): Fórmula (=I{fila}-J{fila})
 * 2. Columna L ("Estado del credito"): Fórmula automática
 *    (=IF(ISBLANK(A{fila}), "", IF(K{fila}<=5, "Cancelado", "Activo")))
 *    - Si saldo pendiente <= $5 pesos, cambia a "Cancelado" y se pinta GRIS (#e2e8f0).
 *    - Si saldo pendiente > $5 pesos, se mantiene en "Activo" y se pinta VERDE (#d1fae5).
 * 3. Columna M ("Intereses Cobrados"): Fórmula inteligente
 *    (=IF(OR(REGEXMATCH(UPPER(L{fila}), "CANCEL|PAGAD|FINALIZ"), K{fila}<=5), H{fila}, 0))
 * 4. Tablas de Amortización: Sistema Francés Dinámico
 *    (intereses sobre saldo de capital y saldo inicial = monto prestado desembolsado).
 */

/**
 * HELPER PARA OBTENER PESTAÑAS DE FORMA FLEXIBLE (INSENSIBLE A MAYÚSCULAS Y PLURALES)
 */
function getSheetFlexible(ss, targetName) {
  if (!ss) return null;
  var sheets = ss.getSheets();
  var targetUpper = targetName.trim().toUpperCase();
  for (var i = 0; i < sheets.length; i++) {
    var sName = sheets[i].getName().trim().toUpperCase();
    if (sName === targetUpper) return sheets[i];
  }
  for (var i = 0; i < sheets.length; i++) {
    var sName = sheets[i].getName().trim().toUpperCase();
    if (sName.indexOf(targetUpper) !== -1 || targetUpper.indexOf(sName) !== -1) {
      return sheets[i];
    }
  }
  return null;
}

function registrarNuevo() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheetForm = getSheetFlexible(ss, "REGISTRO NUEVO");
  
  if (!sheetForm) {
    SpreadsheetApp.getUi().alert("[!] Error: No se encontró la pestaña 'REGISTRO NUEVO'.");
    return;
  }
  
  var opcionRaw = sheetForm.getRange("C4").getValue().toString().trim();
  var nombre = sheetForm.getRange("C6").getValue().toString().trim().toUpperCase();
  var tipo = sheetForm.getRange("C8").getValue().toString().trim().toLowerCase();
  
  var monto = parseFloat(sheetForm.getRange("C10").getValue()) || 0;
  var tasaInput = parseFloat(sheetForm.getRange("C12").getValue()) || 0;
  var plazo = parseInt(sheetForm.getRange("C14").getValue()) || 0;
  
  var fechaInicioRaw = sheetForm.getRange("C16").getValue();
  var fechaInicio = parseFechaInicio(fechaInicioRaw);
  
  if (!nombre) {
    SpreadsheetApp.getUi().alert("[!] Por favor ingrese el Nombre Completo.");
    return;
  }
  
  var isCredito = (opcionRaw.toLowerCase().indexOf("credito") !== -1 || 
                   opcionRaw.toLowerCase().indexOf("crédito") !== -1);
  var isSocioNuevo = (opcionRaw.toLowerCase().indexOf("socio") !== -1);
  
  if (!isCredito && !isSocioNuevo) {
    SpreadsheetApp.getUi().alert("[!] Por favor seleccione el Tipo de Registro en C4.");
    return;
  }

  var tasaDecimal = (tasaInput > 1) ? (tasaInput / 100.0) : tasaInput;
  
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  var sheetAmort = getSheetFlexible(ss, "AMORTIZACIONES");
  var sheetAhorros = getSheetFlexible(ss, "CONTROL AHORRO");
  
  if (isSocioNuevo && sheetAhorros) {
    // Buscar la fila del último socio (para no escribir debajo de la fila de TOTALES)
    var maxRowAhorros = Math.max(sheetAhorros.getLastRow(), 25);
    var colA = sheetAhorros.getRange("A5:A" + maxRowAhorros).getValues();
    var lastSocioRow = 4;
    var totalRowIdx = -1;
    for (var i = 0; i < colA.length; i++) {
      var val = (colA[i][0] || "").toString().trim().toUpperCase();
      if (val.indexOf("TOTAL") !== -1 || val.indexOf("SUMA") !== -1) {
        if (totalRowIdx === -1) totalRowIdx = i + 5;
      } else if (val !== "") {
        lastSocioRow = i + 5;
      }
    }
    
    var targetRow = lastSocioRow + 1;
    if (totalRowIdx !== -1 && targetRow >= totalRowIdx) {
      sheetAhorros.insertRowBefore(totalRowIdx);
      targetRow = totalRowIdx;
    }

    var now = new Date();
    var currentYear = now.getFullYear();
    var currentMonth = now.getMonth(); // 0-indexed (8 = September)
    
    // Buscar la columna del mes actual en la fila 3 de encabezados
    var activeColIdx = 20; // Por defecto Columna T (1-indexed 20, Septiembre)
    try {
      var headers = sheetAhorros.getRange(3, 1, 1, 37).getValues()[0];
      for (var col = 2; col < 36; col++) {
        var hVal = headers[col];
        if (hVal instanceof Date && !isNaN(hVal.getTime())) {
          if (hVal.getFullYear() === currentYear && hVal.getMonth() === currentMonth) {
            activeColIdx = col + 1;
            break;
          }
        }
      }
    } catch (err) {}
    
    var newSocioRow = [];
    newSocioRow.push(nombre); // Col A: Socio
    newSocioRow.push(monto > 0 ? monto : ""); // Col B: Aporte Base
    
    // Col C (3) a Col AJ (36): Meses
    for (var c = 3; c <= 36; c++) {
      if (c === activeColIdx && monto > 0) {
        newSocioRow.push(monto);
      } else {
        newSocioRow.push("");
      }
    }
    
    // Col AK (37): Fórmula Total Anual
    var formulaTotalAnual = "=SUM(C" + targetRow + ":AJ" + targetRow + ")";
    newSocioRow.push(formulaTotalAnual);
    
    sheetAhorros.getRange(targetRow, 1, 1, newSocioRow.length).setValues([newSocioRow]);
  }

  if (isCredito && monto > 0 && plazo > 0) {
    var lastRowFlujo = sheetFlujo.getLastRow();
    var nextId = 1;
    if (lastRowFlujo >= 2) {
      var lastIdVal = sheetFlujo.getRange(lastRowFlujo, 1).getValue();
      nextId = (!isNaN(lastIdVal) && lastIdVal !== "") ? parseInt(lastIdVal) + 1 : lastRowFlujo;
    }
    
    var cuotaFija = (tasaDecimal > 0)
      ? (monto * tasaDecimal) / (1 - Math.pow(1 + tasaDecimal, -plazo))
      : (monto / plazo);
    cuotaFija = Math.round(cuotaFija * 100) / 100;
    
    var totalAPagar = Math.round((cuotaFija * plazo) * 100) / 100;
    var totalInteres = Math.round((totalAPagar - monto) * 100) / 100;
    var abonosIniciales = 0;
    
    var targetRow = lastRowFlujo + 1;
    
    var formulaSaldoPendiente = "=I" + targetRow + "-J" + targetRow;
    var formulaEstadoCredito = '=IF(ISBLANK(A' + targetRow + '), "", IF(K' +
      targetRow + '<=5, "Cancelado", "Activo"))';
    var condCancel = 'REGEXMATCH(UPPER(L' + targetRow + '), "CANCEL|PAGAD|FINALIZ")';
    var condSaldoK = 'AND(ISNUMBER(K' + targetRow + '), K' + targetRow + '<=5)';
    var formulaInteresCobrado = '=IF(ISBLANK(A' + targetRow + '), "", IF(OR(' +
      condCancel + ', ' + condSaldoK + '), H' + targetRow + ', 0))';
    
    var nuevaFilaFlujo = [
      nextId, nombre, tipo, monto, tasaDecimal, plazo,
      cuotaFija, totalInteres, totalAPagar, abonosIniciales,
      formulaSaldoPendiente, formulaEstadoCredito, formulaInteresCobrado
    ];
    
    sheetFlujo.appendRow(nuevaFilaFlujo);
    
    if (sheetAmort) {
      var lastRowAmort = sheetAmort.getLastRow();
      if (lastRowAmort > 1) {
        sheetAmort.appendRow([" ", " ", " ", " ", " "]);
        var blankRowIdx = sheetAmort.getLastRow();
        sheetAmort.getRange(blankRowIdx, 1, 1, 5)
          .clearFormat()
          .setBackground(null)
          .setFontColor("#ffffff");
      }
      
      var startRowHeader = sheetAmort.getLastRow() + 1;
      var headerNombre = "# " + nextId + " - " + nombre + " (" + tipo.toUpperCase() + ")";
      sheetAmort.appendRow([headerNombre, "CUOTA", "ABONO A K", "INTERESES", "SALDO"]);
      
      var fechaDesembolsoStr = formatDateDDMMYYYY(fechaInicio);
      sheetAmort.appendRow([fechaDesembolsoStr, 0, 0, 0, monto]);
      
      var saldoActual = monto;
      var cuotaExacta = (tasaDecimal > 0)
        ? (monto * tasaDecimal) / (1 - Math.pow(1 + tasaDecimal, -plazo))
        : (monto / plazo);
      
      for (var i = 1; i <= plazo; i++) {
        var fechaCuotaStr = getPaymentDate(fechaInicio, i);
        var interesExacto = saldoActual * tasaDecimal;
        var abonoKExacto = (i === plazo) ? saldoActual : (cuotaExacta - interesExacto);
        var saldoNuevo = (i === plazo) ? 0 : (saldoActual - abonoKExacto);
        
        var cuotaMostrar = Math.round(cuotaExacta * 100) / 100;
        var abonoKMostrar = Math.round(abonoKExacto * 100) / 100;
        var intMostrar = Math.round(interesExacto * 100) / 100;
        var saldoMostrar = (i === plazo) ? 0 : Math.round(saldoNuevo * 100) / 100;
        
        saldoActual = saldoNuevo;
        sheetAmort.appendRow([
          fechaCuotaStr, cuotaMostrar, abonoKMostrar, intMostrar, Math.max(0, saldoMostrar)
        ]);
      }
      
      var endRowTable = sheetAmort.getLastRow();
      var numTableRows = endRowTable - startRowHeader + 1;
      
      var headerRange = sheetAmort.getRange(startRowHeader, 1, 1, 5);
      headerRange.setBackground("#1e3a8a")
        .setFontColor("#ffffff")
        .setFontWeight("bold")
        .setHorizontalAlignment("center");
      
      var dataRange = sheetAmort.getRange(startRowHeader + 1, 1, numTableRows - 1, 5);
      dataRange.setFontColor("#000000").setFontFamily("Roboto");
      sheetAmort.getRange(startRowHeader + 1, 1, numTableRows - 1, 1)
        .setHorizontalAlignment("left");
      sheetAmort.getRange(startRowHeader + 1, 2, numTableRows - 1, 4)
        .setHorizontalAlignment("right");
      sheetAmort.getRange(startRowHeader + 1, 2, numTableRows - 1, 4)
        .setNumberFormat("$#,##0.00");
      
      sheetAmort.getRange(startRowHeader + 1, 1, 1, 5)
        .setBackground("#e6f4ea")
        .setFontWeight("bold");
      sheetAmort.setColumnWidth(1, 145);
      sheetAmort.setColumnWidth(2, 125);
      sheetAmort.setColumnWidth(3, 125);
      sheetAmort.setColumnWidth(4, 125);
      sheetAmort.setColumnWidth(5, 135);
    }
  }
  
  colorearFlujoPrestamos();
  
  // Actualizar lista desplegable del Asistente de Abonos si la pestaña existe
  try {
    var sheetAbonos = getSheetAbonos(ss);
    if (sheetAbonos && sheetFlujo) {
      var ruleId = SpreadsheetApp.newDataValidation()
        .requireValueInRange(sheetFlujo.getRange("A2:A500"), true)
        .setAllowInvalid(true)
        .build();
      sheetAbonos.getRange("C6").setDataValidation(ruleId);
    }
  } catch (e) {}

  SpreadsheetApp.getUi().alert(
    "[OK] ¡Registro completado con éxito!\n\nParticipante: " + nombre
  );
  sheetForm.getRange("C6").setValue("");
  sheetForm.getRange("C10").setValue("");
  sheetForm.getRange("C14").setValue("");
  sheetForm.getRange("C16").setValue("");
}

/**
 * COLOREAR ÚNICAMENTE LA COLUMNA L (ESTADO DEL CRÉDITO)
 */
function colorearFlujoPrestamos() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  if (!sheetFlujo) return;
  
  var ids = sheetFlujo.getRange("A2:A").getValues();
  var count = 0;
  for (var i = 0; i < ids.length; i++) {
    if (ids[i][0] !== "" && ids[i][0] !== null) count++;
    else break;
  }
  if (count === 0) return;
  
  var rangeColL = sheetFlujo.getRange(2, 12, count, 1);
  var valuesColL = rangeColL.getValues();
  var saldoValues = sheetFlujo.getRange(2, 11, count, 1).getValues();
  
  var backgroundColors = [];
  var fontColors = [];
  
  for (var i = 0; i < count; i++) {
    var estadoRaw = String(valuesColL[i][0] || "").toUpperCase().trim();
    var saldo = parseFloat(saldoValues[i][0]) || 0;
    
    if (
      estadoRaw.indexOf("CANCEL") !== -1 || 
      estadoRaw.indexOf("PAGAD") !== -1 || 
      estadoRaw.indexOf("FINALIZ") !== -1 || 
      (saldo <= 5 && estadoRaw.indexOf("ACTIVO") === -1)
    ) {
      backgroundColors.push(["#e2e8f0"]);
      fontColors.push(["#475569"]);
    } else if (estadoRaw.indexOf("MORA") !== -1 || estadoRaw.indexOf("INACTIV") !== -1) {
      backgroundColors.push(["#fee2e2"]);
      fontColors.push(["#991b1b"]);
    } else {
      backgroundColors.push(["#d1fae5"]);
      fontColors.push(["#065f46"]);
    }
  }
  
  rangeColL.setBackgrounds(backgroundColors);
  rangeColL.setFontColors(fontColors);
  rangeColL.setFontWeight("bold");
  rangeColL.setHorizontalAlignment("center");
}

/**
 * REPARAR TODAS LAS FÓRMULAS EN BLOQUE (COLUMNAS K, L Y M)
 */
function repararTodasLasFormulas() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  if (!sheetFlujo) return;
  
  var ids = sheetFlujo.getRange("A2:A").getValues();
  var count = 0;
  for (var i = 0; i < ids.length; i++) {
    if (ids[i][0] !== "" && ids[i][0] !== null) count++;
    else break;
  }
  if (count === 0) return;
  
  var formulasK = [];
  var formulasL = [];
  var formulasM = [];
  
  for (var i = 0; i < count; i++) {
    var r = i + 2;
    formulasK.push(["=I" + r + "-J" + r]);
    formulasL.push([
      '=IF(ISBLANK(A' + r + '), "", IF(K' + r + '<=5, "Cancelado", "Activo"))'
    ]);
    var condCancel = 'REGEXMATCH(UPPER(L' + r + '), "CANCEL|PAGAD|FINALIZ")';
    var condSaldoK = 'AND(ISNUMBER(K' + r + '), K' + r + '<=5)';
    var calcProporcional = 'IF(I' + r + '>0, MIN(H' + r + ', ROUND(J' + r + ' * (H' + r + ' / I' + r + '), 2)), 0)';
    var formulaM = '=IF(ISBLANK(A' + r + '), "", IF(OR(' +
      condCancel + ', ' + condSaldoK + '), H' + r + ', ' + calcProporcional + '))';
    formulasM.push([formulaM]);
  }
  
  sheetFlujo.getRange(2, 11, count, 1).setFormulas(formulasK);
  sheetFlujo.getRange(2, 12, count, 1).setFormulas(formulasL);
  sheetFlujo.getRange(2, 13, count, 1).setFormulas(formulasM);
  
  colorearFlujoPrestamos();
  SpreadsheetApp.getUi().alert("[OK] ¡Se actualizaron " + count + " registros en instantáneo!");
}

function onEdit(e) {
  if (!e || !e.range) return;
  var sheet = e.range.getSheet();
  var sheetName = sheet.getName().trim().toUpperCase();
  if (sheetName === "FLUJO PRESTAMOS") {
    colorearFlujoPrestamos();
  } else if (sheetName.indexOf("ABONO") !== -1) {
    var row = e.range.getRow();
    var col = e.range.getColumn();
    // Si se modifican celdas de entrada clave en la columna C (C6, C18, C19, C20, C21)
    if (col === 3 && (row === 6 || (row >= 18 && row <= 21))) {
      simularAbonoEnAsistente(sheet);
    }
  }
}

function getSafeTimeZone() {
  try {
    var ssTz = SpreadsheetApp.getActiveSpreadsheet().getSpreadsheetTimeZone();
    if (typeof ssTz === "string" && ssTz.trim().length > 0) return ssTz.trim();
  } catch (e) {}
  try {
    var scriptTz = Session.getScriptTimeZone();
    if (typeof scriptTz === "string" && scriptTz.trim().length > 0) return scriptTz.trim();
  } catch (e) {}
  return "America/Bogota";
}

function parseFechaInicio(val) {
  var tz = getSafeTimeZone();
  if (val instanceof Date && !isNaN(val.getTime())) {
    var strDate = Utilities.formatDate(val, tz, "dd/MM/yyyy");
    var p = strDate.split("/");
    return new Date(parseInt(p[2], 10), parseInt(p[1], 10) - 1, parseInt(p[0], 10), 12, 0, 0);
  }
  if (typeof val === "string" && val.trim() !== "") {
    var parts = val.trim().split(/[\/\-\.]/);
    if (parts.length === 3) {
      if (parts[0].length <= 2 && parts[2].length === 4) {
        return new Date(
          parseInt(parts[2], 10),
          parseInt(parts[1], 10) - 1,
          parseInt(parts[0], 10),
          12, 0, 0
        );
      }
      if (parts[0].length === 4) {
        return new Date(
          parseInt(parts[0], 10),
          parseInt(parts[1], 10) - 1,
          parseInt(parts[0], 10),
          12, 0, 0
        );
      }
    }
  }
  var now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate(), 12, 0, 0);
}

function getPaymentDate(startDate, monthOffset) {
  var year = startDate.getFullYear();
  var month = startDate.getMonth() + monthOffset;
  var originalDay = startDate.getDate();
  var d = new Date(year, month, originalDay, 12, 0, 0);
  if (d.getDate() !== originalDay) d.setDate(0);
  return formatDateDDMMYYYY(d);
}

function formatDateDDMMYYYY(d) {
  var tz = getSafeTimeZone();
  return Utilities.formatDate(d, tz, "dd/MM/yyyy");
}

/**
 * MENÚ PERSONALIZADO EN GOOGLE SHEETS
 */
function onOpen() {
  var ui = SpreadsheetApp.getUi();
  ui.createMenu(" Fondo Vecinos")
    .addItem(" Abrir / Crear Asistente Abonos a Capital", "crearAsistenteAbonosExtraordinarios")
    .addItem(" Recalcular / Simular Asistente", "simularAbonoEnAsistente")
    .addItem(" Aplicar Abono a Capital (Desde Asistente)", "aplicarAbonoExtraordinario")
    .addSeparator()
    .addItem(" Aplicar Liquidación a Resumen General (C23)", "aplicarLiquidacionAResumen")
    .addSeparator()
    .addItem("📊 Generar / Actualizar LIQUIDADOR ANUAL 2026", "crearPestanaLiquidadorAnual")
    .addSeparator()
    .addItem(" Actualizar Amortizaciones Anteriores al Sistema Francés",
             "actualizarAmortizacionesAnteriores")
    .addItem("Configurar Fila de Liquidaciones en RESUMEN GENERAL",
             "configurarFilaLiquidacionesManual")
    .addItem("Reparar Fórmulas Flujo Préstamos", "repararTodasLasFormulas")
    .addToUi();
}

/**
 * ASEGURA QUE EXISTA LA PESTAÑA 'HISTORIAL LIQUIDACIONES'
 */
function asegurarHistorialLiquidaciones(ss) {
  var sheetHistorial = getSheetFlexible(ss, "HISTORIAL LIQUIDACIONES");
  if (!sheetHistorial) {
    sheetHistorial = ss.insertSheet("HISTORIAL LIQUIDACIONES");
    sheetHistorial.setTabColor("#dc2626");
    
    var headers = [
      "Fecha Liquidación",
      "Socio Retirado",
      "Motivo",
      "Aportes Devueltos",
      "Utilidad Rifas",
      "Intereses Ganados",
      "Total Deducciones",
      "Neto Pagado (Salida)",
      "Fecha Registro"
    ];
    
    sheetHistorial.getRange(1, 1, 1, headers.length).setValues([headers]);
    sheetHistorial.getRange(1, 1, 1, headers.length)
      .setBackground("#1e293b")
      .setFontColor("#ffffff")
      .setFontWeight("bold")
      .setHorizontalAlignment("center");
    sheetHistorial.setRowHeight(1, 32);
    
    sheetHistorial.setColumnWidth(1, 130);
    sheetHistorial.setColumnWidth(2, 220);
    sheetHistorial.setColumnWidth(3, 200);
    sheetHistorial.setColumnWidth(4, 140);
    sheetHistorial.setColumnWidth(5, 130);
    sheetHistorial.setColumnWidth(6, 140);
    sheetHistorial.setColumnWidth(7, 140);
    sheetHistorial.setColumnWidth(8, 160);
    sheetHistorial.setColumnWidth(9, 160);
    
    sheetHistorial.setFrozenRows(1);
  }
  return sheetHistorial;
}

/**
 * ASEGURA QUE EXISTA LA FILA 'LIQUIDACIONES PAGADAS' EN 'RESUMEN GENERAL'
 * Se posiciona exactamente después de 'CAJA EFECTIVO' y antes de 'TOTAL'.
 */
function asegurarFilaLiquidacionesEnResumen(ss) {
  var sheetResumen = getSheetFlexible(ss, "RESUMEN GENERAL");
  if (!sheetResumen) return null;
  
  var lastRow = sheetResumen.getLastRow();
  if (lastRow < 1) return null;
  var values = sheetResumen.getRange("B1:B" + lastRow).getValues();
  
  var filaCaja = -1;
  var filaLiq = -1;
  var filaTotal = -1;
  var filaBanco = -1;
  
  for (var i = 0; i < values.length; i++) {
    var val = (values[i][0] || "").toString().trim().toUpperCase();
    if (val.indexOf("EN BANCO") !== -1) filaBanco = i + 1;
    if (val.indexOf("CAJA EFECTIVO") !== -1) filaCaja = i + 1;
    if (val.indexOf("LIQUIDACI") !== -1) filaLiq = i + 1;
    if (val === "TOTAL") filaTotal = i + 1;
  }
  
  // Si la fila ya existe
  if (filaLiq !== -1) {
    sheetResumen.getRange("C" + filaLiq)
      .setFormula("=IFERROR(SUM('HISTORIAL LIQUIDACIONES'!H2:H), 0)");
    sheetResumen.getRange("C" + filaLiq).setNumberFormat("$#,##0");
    if (filaTotal !== -1 && filaBanco !== -1 && filaCaja !== -1) {
      sheetResumen.getRange("C" + filaTotal)
        .setFormula("=C" + filaBanco + "-C" + filaCaja + "-C" + filaLiq);
    }
    return filaLiq;
  }
  
  // Si no existe, determinar posición (justo antes de TOTAL o después de CAJA EFECTIVO)
  var insertAt = (filaTotal !== -1) ? filaTotal : ((filaCaja !== -1) ? filaCaja + 1 : 13);
  sheetResumen.insertRowBefore(insertAt);
  
  // Actualizar referencias tras la inserción
  filaBanco = (filaBanco >= insertAt) ? filaBanco + 1 : filaBanco;
  filaCaja = (filaCaja >= insertAt) ? filaCaja + 1 : filaCaja;
  var nuevaFilaTotal = insertAt + 1;
  
  // Configurar celda de liquidaciones
  sheetResumen.getRange("B" + insertAt).setValue("LIQUIDACIONES PAGADAS (SOCIOS RETIRADOS)")
    .setFontWeight("bold")
    .setFontColor("#991b1b");
  sheetResumen.getRange("C" + insertAt)
    .setFormula("=IFERROR(SUM('HISTORIAL LIQUIDACIONES'!H2:H), 0)")
    .setNumberFormat("$#,##0")
    .setFontWeight("bold")
    .setBackground("#fee2e2")
    .setFontColor("#991b1b");
    
  // Configurar celda de TOTAL
  if (filaBanco === -1) filaBanco = insertAt - 2;
  if (filaCaja === -1) filaCaja = insertAt - 1;
  sheetResumen.getRange("B" + nuevaFilaTotal).setValue("TOTAL").setFontWeight("bold");
  sheetResumen.getRange("C" + nuevaFilaTotal)
    .setFormula("=C" + filaBanco + "-C" + filaCaja + "-C" + insertAt)
    .setNumberFormat("$#,##0")
    .setFontWeight("bold");
    
  // Bordes
  sheetResumen.getRange("B" + insertAt + ":C" + nuevaFilaTotal).setBorder(
    true, true, true, true, true, true, "#cbd5e1",
    SpreadsheetApp.BorderStyle.SOLID
  );
  
  return insertAt;
}

/**
 * MENÚ: CONFIGURAR MANUALMENTE LA FILA DE LIQUIDACIONES EN RESUMEN GENERAL
 */
function configurarFilaLiquidacionesManual() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  asegurarHistorialLiquidaciones(ss);
  asegurarFilaLiquidacionesEnResumen(ss);
  SpreadsheetApp.getUi().alert(
    "Configuracion Exitosa: Fila de liquidaciones configurada correctamente en RESUMEN GENERAL."
  );
}

/**
 * APLICAR LIQUIDACIÓN AL RESUMEN GENERAL (BOTÓN EN PESTAÑA LIQUIDADOR)
 */
function aplicarLiquidacionAResumen() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var ui = SpreadsheetApp.getUi();
  
  var sheetLiq = getSheetFlexible(ss, "LIQUIDADOR");
  if (!sheetLiq) {
    ui.alert("Error: No se encontro la pestaña LIQUIDADOR. Verifique el nombre de la hoja.");
    return;
  }
  
  // 1. Obtener y validar el valor neto a liquidar de la celda C23
  var valNetoRaw = sheetLiq.getRange("C23").getValue();
  var netoPagar = parseFloat(valNetoRaw);
  
  if (isNaN(netoPagar) || netoPagar <= 0) {
    ui.alert(
      "Atencion: La celda C23 esta vacia o en cero. " +
      "Defina la liquidacion en LIQUIDADOR antes de presionar el boton."
    );
    return;
  }
  
  // 2. Datos informativos adicionales (para el comprobante e historial)
  var socioNombre = (sheetLiq.getRange("C4").getValue() || "").toString().trim();
  if (!socioNombre) socioNombre = "SOCIO NO ESPECIFICADO";
  
  var fechaLiqVal = sheetLiq.getRange("C5").getValue();
  var fechaLiqStr = "";
  if (fechaLiqVal instanceof Date && !isNaN(fechaLiqVal.getTime())) {
    fechaLiqStr = formatDateDDMMYYYY(fechaLiqVal);
  } else if (fechaLiqVal) {
    fechaLiqStr = fechaLiqVal.toString().trim();
  } else {
    fechaLiqStr = formatDateDDMMYYYY(new Date());
  }
  
  var motivo = (sheetLiq.getRange("C6").getValue() || "").toString().trim() ||
    "Retiro voluntario / Liquidacion";
  var totalAportes = parseFloat(sheetLiq.getRange("C11").getValue()) || 0;
  var utilRifas = parseFloat(sheetLiq.getRange("C12").getValue()) || 0;
  var intGanados = parseFloat(sheetLiq.getRange("C13").getValue()) || 0;
  var totalDeducciones = parseFloat(sheetLiq.getRange("C21").getValue()) || 0;
  var formattedNeto = "$" + Math.round(netoPagar).toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  
  // 3. Confirmación previa en pantalla
  var mensajeConfirmacion = "¿Desea aplicar y descontar esta liquidacion en el Fondo?\n\n" +
    "- Socio: " + socioNombre + "\n" +
    "- Fecha: " + fechaLiqStr + "\n" +
    "- Motivo: " + motivo + "\n" +
    "- VALOR NETO A DESCONTAR (C23): " + formattedNeto + "\n\n" +
    "Efectos al confirmar:\n" +
    "1. Se archivara el comprobante en HISTORIAL LIQUIDACIONES.\n" +
    "2. Se creara / actualizara la celda en RESUMEN GENERAL debajo de CAJA EFECTIVO.\n" +
    "3. El Total del Fondo restara este valor automaticamente.\n" +
    "4. Tus tablas de CONTROL AHORRO y prestamos no se modificaran.";
    
  var respuesta = ui.alert(
    "Confirmar Aplicacion de Liquidacion",
    mensajeConfirmacion,
    ui.ButtonSet.YES_NO
  );
  if (respuesta !== ui.Button.YES) {
    ui.alert("Operacion cancelada: No se realizo ninguna modificacion.");
    return;
  }
  
  // 4. Registrar en HISTORIAL LIQUIDACIONES
  var sheetHistorial = asegurarHistorialLiquidaciones(ss);
  var nextRowHistorial = sheetHistorial.getLastRow() + 1;
  var ahoraStr = Utilities.formatDate(new Date(), getSafeTimeZone(), "dd/MM/yyyy HH:mm:ss");
  
  sheetHistorial.getRange(nextRowHistorial, 1, 1, 9).setValues([[
    fechaLiqStr,
    socioNombre.toUpperCase(),
    motivo,
    totalAportes,
    utilRifas,
    intGanados,
    totalDeducciones,
    netoPagar,
    ahoraStr
  ]]);
  
  sheetHistorial.getRange(nextRowHistorial, 4, 1, 5).setNumberFormat("$#,##0");
  sheetHistorial.getRange(nextRowHistorial, 1, 1, 9).setHorizontalAlignment("left");
  sheetHistorial.getRange(nextRowHistorial, 4, 1, 5).setHorizontalAlignment("right");
  sheetHistorial.getRange(nextRowHistorial, 8).setFontWeight("bold").setFontColor("#991b1b");
  
  // 5. Asegurar y sincronizar fila en RESUMEN GENERAL (debajo de CAJA EFECTIVO y antes de TOTAL)
  asegurarFilaLiquidacionesEnResumen(ss);
  
  // 6. Mensaje de éxito
  var resumenExito = "Liquidacion aplicada con exito:\n\n" +
    "- Socio: " + socioNombre.toUpperCase() + "\n" +
    "- Monto Neto Liquidado: " + formattedNeto + "\n" +
    "- Se desconto en RESUMEN GENERAL debajo de CAJA EFECTIVO.\n" +
    "- El comprobante quedo registrado en HISTORIAL LIQUIDACIONES.";
    
  ui.alert(resumenExito);
}

/**
 * ALIAS PARA COMPATIBILIDAD CON BOTONES PREVIOS O MENÚ
 */
function procesarLiquidacion() {
  aplicarLiquidacionAResumen();
}

/**
 * ACTUALIZAR AMORTIZACIONES ANTERIORES AL SISTEMA FRANCÉS DINÁMICO
 * 
 * Recorre la hoja AMORTIZACIONES, detecta las tablas que fueron creadas con el saldo inicial
 * igual al total a pagar o con abonos estáticos, y las recalcula usando el sistema francés:
 * - Saldo inicial = Capital desembolsado (monto real prestado).
 * - Intereses = Saldo anterior * tasa.
 * - Abono a Capital = Cuota - Intereses.
 * - Saldo = Saldo anterior - Abono a Capital.
 * Conserva intactas todas las fechas de desembolso y de cada cuota.
 */
function actualizarAmortizacionesAnteriores() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var ui = SpreadsheetApp.getUi();
  
  var sheetAmort = getSheetFlexible(ss, "AMORTIZACIONES");
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  
  if (!sheetAmort || !sheetFlujo) {
    ui.alert("[!] Error: No se encontraron las pestañas 'AMORTIZACIONES' o 'FLUJO PRESTAMOS'.");
    return;
  }
  
  var confirm = ui.alert(
    "Actualizar Tablas de Amortización al Sistema Francés",
    "Esta función actualizará las tablas de amortización que tenían abonos fijos o saldo inicial inflado:\n\n" +
    "- Saldo inicial mostrará el capital prestado (Monto real desembolsado).\n" +
    "- Intereses y Abonos a Capital variarán dinámicamente mes a mes según el saldo real.\n" +
    "- Las fechas de desembolso y de cada cuota se mantendrán intactas.\n" +
    "- No afectará fórmulas ni datos de otras pestañas.\n\n" +
    "¿Desea proceder?",
    ui.ButtonSet.YES_NO
  );
  
  if (confirm !== ui.Button.YES) {
    ui.alert("Operación cancelada. No se realizaron cambios.");
    return;
  }
  
  // 1. Cargar créditos de FLUJO PRESTAMOS
  var lastRowFlujo = sheetFlujo.getLastRow();
  var flujoData = sheetFlujo.getRange(2, 1, Math.max(1, lastRowFlujo - 1), 7).getValues();
  var loans = [];
  
  for (var f = 0; f < flujoData.length; f++) {
    var rawId = flujoData[f][0];
    var rawNom = String(flujoData[f][1] || "").trim();
    var rawTipo = String(flujoData[f][2] || "").trim();
    var rawMonto = parseFloat(flujoData[f][3]) || 0;
    var rawTasa = parseFloat(flujoData[f][4]) || 0;
    var rawPlazo = parseInt(flujoData[f][5]) || 0;
    var rawCuota = parseFloat(flujoData[f][6]) || 0;
    
    if (rawNom !== "" && rawMonto > 0) {
      loans.push({
        id: rawId,
        nombre: rawNom,
        tipo: rawTipo,
        monto: rawMonto,
        tasa: (rawTasa > 1) ? (rawTasa / 100.0) : rawTasa,
        plazo: rawPlazo,
        cuota: rawCuota,
        cleanName: cleanPersonNameHelper(rawNom)
      });
    }
  }
  
  // 2. Escanear AMORTIZACIONES para encontrar bloques de tablas
  var lastRowAmort = sheetAmort.getLastRow();
  var amortValues = sheetAmort.getRange(1, 1, lastRowAmort, 5).getValues();
  
  var updatedCount = 0;
  var r = 0;
  
  while (r < amortValues.length) {
    var valColA = String(amortValues[r][0] || "").trim();
    var valColB = String(amortValues[r][1] || "").trim().toUpperCase();
    
    if (valColB === "CUOTA") {
      var headerRowIdx = r + 1; // 1-indexed para rangos de la hoja
      var desembolsoRowIdx = headerRowIdx + 1;
      var firstPayRowIdx = desembolsoRowIdx + 1;
      
      var endPay = r + 2;
      while (endPay < amortValues.length) {
        var vColA = String(amortValues[endPay][0] || "").trim();
        var vCuotaVal = amortValues[endPay][1];
        var vCuotaStr = String(vCuotaVal !== null && vCuotaVal !== undefined ? vCuotaVal : "").trim().toUpperCase();
        if (vCuotaStr === "" || vColA.indexOf("#") === 0 || vCuotaStr === "CUOTA") {
          break;
        }
        endPay++;
      }
      
      var numCuotas = endPay - (r + 2);
      var cleanHeader = cleanPersonNameHelper(valColA);
      
      if (cleanHeader !== "" && numCuotas >= 1) {
        var initBalActual = parseFloat(amortValues[r + 1][4]) || 0;
        var primerAbono = (numCuotas >= 1) ? (parseFloat(amortValues[r + 2][2]) || 0) : 0;
        var segundoAbono = (numCuotas >= 2) ? (parseFloat(amortValues[r + 3][2]) || 0) : 0;
        
        var abonoSum = 0;
        for (var p = r + 2; p < endPay; p++) {
          abonoSum += (parseFloat(amortValues[p][2]) || 0);
        }
        
        var isPlano = (numCuotas >= 2 && Math.abs(primerAbono - segundoAbono) < 0.01) ||
                      (numCuotas === 1 && initBalActual > abonoSum);
        
        if (isPlano || initBalActual > (abonoSum * 1.01)) {
          var matchedLoan = null;
          var candidates = [];
          for (var l = 0; l < loans.length; l++) {
            var lName = loans[l].cleanName;
            if (lName === cleanHeader ||
                lName.indexOf(cleanHeader) !== -1 ||
                cleanHeader.indexOf(lName) !== -1) {
              candidates.push(loans[l]);
            }
          }
          
          if (candidates.length === 1) {
            matchedLoan = candidates[0];
          } else if (candidates.length > 1) {
            matchedLoan = candidates[0];
            var minDiff = 999999999;
            for (var c = 0; c < candidates.length; c++) {
              var diff = Math.abs(candidates[c].plazo - numCuotas) * 10000000 +
                         Math.abs(candidates[c].monto - abonoSum);
              if (diff < minDiff) {
                minDiff = diff;
                matchedLoan = candidates[c];
              }
            }
          }
          
          if (matchedLoan) {
            var mMonto = matchedLoan.monto;
            var mTasa = matchedLoan.tasa;
            var mPlazo = numCuotas;
            var mCuotaExacta = (mTasa > 0)
              ? (mMonto * mTasa) / (1 - Math.pow(1 + mTasa, -mPlazo))
              : (mMonto / mPlazo);
            
            // Actualizar encabezado para incluir ID correcto
            var newHeaderStr = "# " + matchedLoan.id + " - " +
              matchedLoan.nombre + " (" + matchedLoan.tipo.toUpperCase() + ")";
            sheetAmort.getRange(headerRowIdx, 1).setValue(newHeaderStr);
            
            // Actualizar fila desembolso (Col E = Monto real de capital)
            sheetAmort.getRange(desembolsoRowIdx, 2, 1, 4).setValues([[0, 0, 0, mMonto]]);
            
            // Recalcular cuotas con amortización francesa dinámica
            var saldoActual = mMonto;
            var cuotasNuevas = [];
            
            for (var i = 1; i <= mPlazo; i++) {
              var interesExacto = saldoActual * mTasa;
              var abonoKExacto = (i === mPlazo) ? saldoActual : (mCuotaExacta - interesExacto);
              var saldoNuevo = (i === mPlazo) ? 0 : (saldoActual - abonoKExacto);
              
              var cuotaMostrar = Math.round(mCuotaExacta * 100) / 100;
              var abonoKMostrar = Math.round(abonoKExacto * 100) / 100;
              var intMostrar = Math.round(interesExacto * 100) / 100;
              var saldoMostrar = (i === mPlazo) ? 0 : Math.round(saldoNuevo * 100) / 100;
              
              saldoActual = saldoNuevo;
              cuotasNuevas.push([
                cuotaMostrar, abonoKMostrar, intMostrar, Math.max(0, saldoMostrar)
              ]);
            }
            
            sheetAmort.getRange(firstPayRowIdx, 2, numCuotas, 4).setValues(cuotasNuevas);
            
            // Formatear columnas B a E como moneda
            sheetAmort.getRange(desembolsoRowIdx, 2, numCuotas + 1, 4)
              .setNumberFormat("$#,##0.00");
            updatedCount++;
          }
        }
      }
      
      r = endPay;
    } else {
      r++;
    }
  }
  
  SpreadsheetApp.getUi().alert(
    "[OK] ¡Proceso completado con éxito!\n\n" +
    "Se actualizaron " + updatedCount + " tablas de amortización al formato francés dinámico."
  );
}

/**
 * HELPER PARA NORMALIZAR NOMBRES EN Apps Script
 */
function cleanPersonNameHelper(nameStr) {
  if (!nameStr) return "";
  var s = String(nameStr).toUpperCase();
  var regexLimpieza = /[\#\-\d]|(\([A-ZÁÉÍÓÚ ]+\))|TERCERO|SOCIO|CREDITO|CRÉDITO/gi;
  s = s.replace(regexLimpieza, "");
  return s.replace(/\s+/g, " ").trim();
}

// ============================================================================
//  ASISTENTE Y SIMULADOR DE ABONOS A CAPITAL
// ============================================================================

/**
 * OBTENER LA PESTAÑA DE ASISTENTE DE ABONOS DE FORMA INTELIGENTE
 * Soporta 'ABONOS A CAPITAL', 'ABONOS EXTRAORDINARIOS' o cualquier nombre que contenga 'ABONO'.
 */
function getSheetAbonos(ss) {
  if (!ss) return null;
  var s = getSheetFlexible(ss, "ABONOS A CAPITAL");
  if (s) return s;
  s = getSheetFlexible(ss, "ABONOS EXTRAORDINARIOS");
  if (s) return s;
  var sheets = ss.getSheets();
  for (var i = 0; i < sheets.length; i++) {
    var nameUpper = sheets[i].getName().trim().toUpperCase();
    if (nameUpper.indexOf("ABONO") !== -1) {
      return sheets[i];
    }
  }
  return null;
}

/**
 * CREAR O ACTUALIZAR LA PESTAÑA DEL ASISTENTE DE ABONOS A CAPITAL
 */
function crearAsistenteAbonosExtraordinarios() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var ui = SpreadsheetApp.getUi();
  
  var sheet = getSheetAbonos(ss);
  if (!sheet) {
    sheet = ss.insertSheet("ABONOS A CAPITAL");
  }
  
  sheet.setTabColor("#047857");
  sheet.clear();
  sheet.clearFormats();
  
  // Ancho de columnas
  sheet.setColumnWidth(1, 25);   // A: Margen
  sheet.setColumnWidth(2, 270);  // B: Etiquetas entrada
  sheet.setColumnWidth(3, 190);  // C: Valores entrada
  sheet.setColumnWidth(4, 25);   // D: Espaciador
  sheet.setColumnWidth(5, 170);  // E: Card A etiquetas
  sheet.setColumnWidth(6, 130);  // F: Card A valores
  sheet.setColumnWidth(7, 25);   // G: Espaciador
  sheet.setColumnWidth(8, 170);  // H: Card B etiquetas
  sheet.setColumnWidth(9, 130);  // I: Card B valores
  sheet.setColumnWidth(10, 25);  // J: Margen
  
  // 1. Banner Principal
  var banner = sheet.getRange("A1:I2");
  banner.merge();
  banner.setValue(" ASISTENTE DE ABONOS A CAPITAL - FONDO DE VECINOS");
  banner.setBackground("#1e3a8a")
    .setFontColor("#ffffff")
    .setFontSize(13)
    .setFontWeight("bold")
    .setHorizontalAlignment("center")
    .setVerticalAlignment("middle");
  
  var subBanner = sheet.getRange("A3:I3");
  subBanner.merge();
  subBanner.setValue("Simulador y Recálculo Dinámico de Créditos: Opción A (Reducir Plazo) vs. Opción B (Reducir Cuota)");
  subBanner.setBackground("#f1f5f9")
    .setFontColor("#475569")
    .setFontSize(10)
    .setFontStyle("italic")
    .setHorizontalAlignment("center")
    .setVerticalAlignment("middle");
  
  // 2. Sección Entrada de Datos (B5:C15 y B17:C21)
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");

  var hEntrada1 = sheet.getRange("B5:C5");
  hEntrada1.merge().setValue(" 1. DATOS DEL CRÉDITO ACTUAL");
  hEntrada1.setBackground("#0f172a").setFontColor("#ffffff").setFontWeight("bold").setHorizontalAlignment("center");
  
  var labels1 = [
    ["ID del Crédito (Escriba o elija el ID):", ""],
    ["Socio / Deudor:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:B, 2, FALSE), \"-\")"],
    ["Tipo de Participante:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:C, 3, FALSE), \"-\")"],
    ["Monto Prestado Original:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:D, 4, FALSE), 0)"],
    ["Tasa de Interés Mensual:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:E, 5, FALSE), 0)"],
    ["Plazo Original (Meses):", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:F, 6, FALSE), 0)"],
    ["Cuota Fija Mensual Actual:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:G, 7, FALSE), 0)"],
    ["Total Interés Proyectado Original:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:H, 8, FALSE), 0)"],
    ["Total Abonos Registrados Hoy:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:J, 10, FALSE), 0)"],
    ["Saldo Pendiente Actual:", "=IFERROR(VLOOKUP(C6, 'FLUJO PRESTAMOS'!A:K, 11, FALSE), 0)"]
  ];
  sheet.getRange(6, 2, 10, 2).setValues(labels1);
  
  // Regla desplegable para C6 con todos los IDs actuales y futuros (hasta 500 créditos)
  if (sheetFlujo) {
    var ruleId = SpreadsheetApp.newDataValidation()
      .requireValueInRange(sheetFlujo.getRange("A2:A500"), true)
      .setAllowInvalid(true)
      .build();
    sheet.getRange("C6").setDataValidation(ruleId);
  }
  
  // Estilo sección 1
  sheet.getRange("B6:B15").setFontWeight("bold").setFontColor("#1e293b").setBackground("#f8fafc");
  sheet.getRange("C6").setBackground("#fef08a").setFontWeight("bold").setFontSize(12).setHorizontalAlignment("center");
  sheet.getRange("C7:C8").setBackground("#f8fafc").setFontWeight("bold").setFontColor("#0f172a");
  sheet.getRange("C9").setNumberFormat("$#,##0");
  sheet.getRange("C10").setNumberFormat("0.0%");
  sheet.getRange("C11").setNumberFormat("0");
  sheet.getRange("C12:C15").setNumberFormat("$#,##0");
  sheet.getRange("B5:C15").setBorder(true, true, true, true, true, true, "#cbd5e1", SpreadsheetApp.BorderStyle.SOLID);
  
  // Sección 2: Pago extraordinario
  var hEntrada2 = sheet.getRange("B17:C17");
  hEntrada2.merge().setValue(" 2. REGISTRAR PAGO EXTRAORDINARIO");
  hEntrada2.setBackground("#0f172a").setFontColor("#ffffff").setFontWeight("bold").setHorizontalAlignment("center");
  
  var labels2 = [
    ["Numero de Cuota en que se abona:", 1],
    ["Valor TOTAL Pagado (Cuota + Extra):", 500000],
    ["Fecha del Pago (DD/MM/AAAA):", Utilities.formatDate(new Date(), getSafeTimeZone(), "dd/MM/yyyy")],
    ["Opcion Elegida por el Cliente:", "Opcion A: Reducir Plazo (Mantener Cuota)"]
  ];
  sheet.getRange(18, 2, 4, 2).setValues(labels2);
  
  sheet.getRange("B18:B21").setFontWeight("bold").setFontColor("#1e293b").setBackground("#f8fafc");
  sheet.getRange("C18").setBackground("#fef08a").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.getRange("C19").setBackground("#fef08a").setFontWeight("bold").setFontSize(12).setHorizontalAlignment("right").setNumberFormat("$#,##0");
  sheet.getRange("C20").setBackground("#fef08a").setHorizontalAlignment("center");
  sheet.getRange("C21").setBackground("#dbeafe").setFontWeight("bold").setFontColor("#1e40af");
  
  // Regla desplegable para C21
  var ruleOpcion = SpreadsheetApp.newDataValidation()
    .requireValueInList([
      "Opcion A: Reducir Plazo (Mantener Cuota)",
      "Opcion B: Reducir Cuota (Mantener Plazo)"
    ], true)
    .setAllowInvalid(false)
    .build();
  sheet.getRange("C21").setDataValidation(ruleOpcion);
  sheet.getRange("B17:C21").setBorder(true, true, true, true, true, true, "#cbd5e1", SpreadsheetApp.BorderStyle.SOLID);
  
  // 3. Tarjetas Comparativas (Cols E a I)
  var hCardA = sheet.getRange("E5:F5");
  hCardA.merge().setValue("[A] ESCENARIO A: REDUCIR PLAZO");
  hCardA.setBackground("#1e40af").setFontColor("#ffffff").setFontWeight("bold").setHorizontalAlignment("center");
  
  var hCardB = sheet.getRange("H5:I5");
  hCardB.merge().setValue("[B] ESCENARIO B: REDUCIR CUOTA");
  hCardB.setBackground("#065f46").setFontColor("#ffffff").setFontWeight("bold").setHorizontalAlignment("center");
  
  var cardALabels = [
    ["Cuota Mensual:", "Se mantiene"],
    ["Nuevo Plazo Total:", "-"],
    ["Meses que se ahorra:", "-"],
    ["Nuevo Total Intereses:", "-"],
    ["AHORRO EN INTERESES:", "-"]
  ];
  sheet.getRange(6, 5, 5, 2).setValues(cardALabels);
  sheet.getRange("E6:E10").setFontWeight("bold").setBackground("#f8fafc").setFontColor("#1e293b");
  sheet.getRange("F6:F10").setHorizontalAlignment("right").setFontWeight("bold");
  sheet.getRange("E10:F10").setBackground("#dbeafe").setFontColor("#1e40af").setFontSize(11);
  sheet.getRange("E5:F10").setBorder(true, true, true, true, true, true, "#93c5fd", SpreadsheetApp.BorderStyle.SOLID);
  
  var tagA = sheet.getRange("E11:F11");
  tagA.merge().setValue(" Ideal para salir antes de la deuda y pagar menos intereses.");
  tagA.setBackground("#eff6ff").setFontColor("#1e40af").setFontSize(9).setFontStyle("italic").setHorizontalAlignment("center");
  
  var cardBLabels = [
    ["Plazo Total:", "Se mantiene"],
    ["Nueva Cuota Mensual:", "-"],
    ["Ahorro mensual cuota:", "-"],
    ["Nuevo Total Intereses:", "-"],
    ["AHORRO EN INTERESES:", "-"]
  ];
  sheet.getRange(6, 8, 5, 2).setValues(cardBLabels);
  sheet.getRange("H6:H10").setFontWeight("bold").setBackground("#f8fafc").setFontColor("#1e293b");
  sheet.getRange("I6:I10").setHorizontalAlignment("right").setFontWeight("bold");
  sheet.getRange("H10:I10").setBackground("#d1fae5").setFontColor("#065f46").setFontSize(11);
  sheet.getRange("H5:I10").setBorder(true, true, true, true, true, true, "#6ee7b7", SpreadsheetApp.BorderStyle.SOLID);
  
  var tagB = sheet.getRange("H11:I11");
  tagB.merge().setValue(" Ideal para pagar una cuota mensual más baja y tener liquidez.");
  tagB.setBackground("#ecfdf5").setFontColor("#065f46").setFontSize(9).setFontStyle("italic").setHorizontalAlignment("center");
  
  // 4. Mensaje para WhatsApp
  var hWa = sheet.getRange("E13:I13");
  hWa.merge().setValue(" MENSAJE DE PROPUESTA PARA WHATSAPP (COPIAR Y ENVIAR AL SOCIO)");
  hWa.setBackground("#0f172a").setFontColor("#ffffff").setFontWeight("bold").setHorizontalAlignment("center");
  
  var bodyWa = sheet.getRange("E14:I21");
  bodyWa.merge();
  bodyWa.setValue("Ingrese un ID de crédito en C6 para simular la propuesta automáticamente...");
  bodyWa.setBackground("#f8fafc").setFontColor("#334155").setFontSize(9.5).setWrap(true).setVerticalAlignment("top");
  sheet.getRange("E13:I21").setBorder(true, true, true, true, true, true, "#cbd5e1", SpreadsheetApp.BorderStyle.SOLID);
  
  // 5. Botón / Indicador para aplicar
  var bannerBtn = sheet.getRange("B23:I24");
  bannerBtn.merge();
  bannerBtn.setValue(" Para aplicar la opción elegida al crédito:\nMenú superior  Fondo Vecinos ->  Aplicar Abono Extraordinario (Desde Asistente)");
  bannerBtn.setBackground("#fef3c7").setFontColor("#92400e").setFontWeight("bold").setFontSize(11)
    .setHorizontalAlignment("center").setVerticalAlignment("middle")
    .setBorder(true, true, true, true, true, true, "#f59e0b", SpreadsheetApp.BorderStyle.SOLID_MEDIUM);
  
  // Buscar primer crédito activo para prellenar
  if (sheetFlujo) {
    var flujoData = sheetFlujo.getRange("A2:L" + Math.max(2, sheetFlujo.getLastRow())).getValues();
    for (var i = 0; i < flujoData.length; i++) {
      var idRow = flujoData[i][0];
      var estadoRow = String(flujoData[i][11] || "").trim().toLowerCase();
      if (idRow && estadoRow.indexOf("activo") !== -1) {
        sheet.getRange("C6").setValue(idRow);
        break;
      }
    }
  }
  
  // Ejecutar simulación inicial
  simularAbonoEnAsistente(sheet);
  
  ss.setActiveSheet(sheet);
  ui.alert(
    "[OK] ¡Asistente de Abonos Extraordinarios Listo!\n\n" +
    "1. Digite el ID del crédito en la celda C6.\n" +
    "2. Digite la cuota y el valor pagado en C18 y C19.\n" +
    "3. La simulación y el mensaje de WhatsApp se actualizan automáticamente.\n" +
    "4. Cuando el cliente elija, use: Menú  Fondo Vecinos ->  Aplicar Abono Extraordinario."
  );
}

/**
 * HELPER: CÁLCULO MATEMÁTICO DE AMORTIZACIÓN CON ABONO EXTRAORDINARIO (SISTEMA FRANCÉS)
 */
function calcularSimulacionAbono(monto, tasa, plazo, cuotaOrig, kCuota, pagoTotal) {
  var saldo = monto;
  var totalIntPagado = 0;
  var cuotasHistorial = [];
  
  // Cuotas anteriores pagadas normalmente
  for (var i = 1; i < kCuota; i++) {
    var intI = saldo * tasa;
    var abonoKI = cuotaOrig - intI;
    saldo -= abonoKI;
    totalIntPagado += intI;
    cuotasHistorial.push({
      cuota: i,
      valor: cuotaOrig,
      abonoK: abonoKI,
      interes: intI,
      saldo: Math.max(0, saldo)
    });
  }
  
  // Cuota k: pago extraordinario
  var intK = saldo * tasa;
  var abonoKTotal = pagoTotal - intK;
  var saldoPost = Math.max(0, saldo - abonoKTotal);
  totalIntPagado += intK;
  cuotasHistorial.push({
    cuota: kCuota,
    valor: pagoTotal,
    abonoK: abonoKTotal,
    interes: intK,
    saldo: saldoPost
  });
  
  var intOriginal = (cuotaOrig * plazo) - monto;
  
  // OPCIÓN A: Mantener cuota fija original, reducir plazo
  var saldoA = saldoPost;
  var intA = totalIntPagado;
  var scheduleA = cuotasHistorial.slice();
  var cNumA = kCuota + 1;
  while (saldoA > 1) {
    var intCA = saldoA * tasa;
    var cuotaRealA, abonoCA;
    if ((cuotaOrig - intCA) >= saldoA) {
      abonoCA = saldoA;
      cuotaRealA = saldoA + intCA;
      saldoA = 0;
    } else {
      abonoCA = cuotaOrig - intCA;
      cuotaRealA = cuotaOrig;
      saldoA -= abonoCA;
    }
    intA += intCA;
    scheduleA.push({
      cuota: cNumA,
      valor: cuotaRealA,
      abonoK: abonoCA,
      interes: intCA,
      saldo: Math.max(0, saldoA)
    });
    cNumA++;
    if (cNumA > 120) break; // Salvaguarda
  }
  
  var totalMesesA = scheduleA.length;
  var ahorroMesesA = Math.max(0, plazo - totalMesesA);
  var ahorroIntA = Math.max(0, intOriginal - intA);
  
  // OPCIÓN B: Mantener plazo restante original, reducir cuota
  var saldoB = saldoPost;
  var cuotasRestantesB = Math.max(0, plazo - kCuota);
  var scheduleB = cuotasHistorial.slice();
  var intB = totalIntPagado;
  var cuotaNuevaB = 0;
  
  if (cuotasRestantesB > 0 && saldoB > 1) {
    cuotaNuevaB = (tasa > 0)
      ? (saldoB * tasa) / (1 - Math.pow(1 + tasa, -cuotasRestantesB))
      : (saldoB / cuotasRestantesB);
    
    for (var j = kCuota + 1; j <= plazo; j++) {
      var intCB = saldoB * tasa;
      var abonoCB = (j === plazo) ? saldoB : (cuotaNuevaB - intCB);
      saldoB = (j === plazo) ? 0 : (saldoB - abonoCB);
      intB += intCB;
      scheduleB.push({
        cuota: j,
        valor: (j === plazo) ? (abonoCB + intCB) : cuotaNuevaB,
        abonoK: abonoCB,
        interes: intCB,
        saldo: Math.max(0, saldoB)
      });
    }
  }
  
  var ahorroCuotaMensualB = Math.max(0, cuotaOrig - cuotaNuevaB);
  var ahorroIntB = Math.max(0, intOriginal - intB);
  
  return {
    monto: monto,
    tasa: tasa,
    plazoOrig: plazo,
    cuotaOrig: cuotaOrig,
    kCuota: kCuota,
    pagoTotal: pagoTotal,
    intK: intK,
    abonoKTotal: abonoKTotal,
    saldoPost: saldoPost,
    intOriginal: intOriginal,
    optA: {
      totalMeses: totalMesesA,
      ahorroMeses: ahorroMesesA,
      totalInteres: intA,
      ahorroInteres: ahorroIntA,
      schedule: scheduleA
    },
    optB: {
      totalMeses: plazo,
      cuotasRestantes: cuotasRestantesB,
      nuevaCuota: cuotaNuevaB,
      ahorroCuotaMensual: ahorroCuotaMensualB,
      totalInteres: intB,
      ahorroInteres: ahorroIntB,
      schedule: scheduleB
    }
  };
}

/**
 * RECALCULAR Y MOSTRAR LA SIMULACIÓN EN VIVO EN LA HOJA 'ABONOS EXTRAORDINARIOS'
 */
function simularAbonoEnAsistente(sheetOpt) {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheet = sheetOpt || getSheetAbonos(ss);
  if (!sheet) return;
  
  var id = parseInt(sheet.getRange("C6").getValue());
  if (isNaN(id) || id <= 0) return;
  
  var kCuota = parseInt(sheet.getRange("C18").getValue()) || 1;
  var pagoTotal = parseFloat(sheet.getRange("C19").getValue()) || 0;
  var fechaPago = sheet.getRange("C20").getValue();
  var opcionElegida = String(sheet.getRange("C21").getValue() || "").trim();
  
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  if (!sheetFlujo) return;
  
  var lastRowFlujo = sheetFlujo.getLastRow();
  if (lastRowFlujo < 2) return;
  
  var flujoData = sheetFlujo.getRange(2, 1, lastRowFlujo - 1, 12).getValues();
  var matched = null;
  
  for (var i = 0; i < flujoData.length; i++) {
    if (parseInt(flujoData[i][0]) === id) {
      var rawTasa = parseFloat(flujoData[i][4]) || 0;
      matched = {
        rowIdx: i + 2,
        id: id,
        nombre: String(flujoData[i][1] || "").trim(),
        tipo: String(flujoData[i][2] || "").trim(),
        monto: parseFloat(flujoData[i][3]) || 0,
        tasa: (rawTasa > 1) ? (rawTasa / 100.0) : rawTasa,
        plazo: parseInt(flujoData[i][5]) || 0,
        cuota: parseFloat(flujoData[i][6]) || 0,
        abonos: parseFloat(flujoData[i][9]) || 0,
        estado: String(flujoData[i][11] || "").trim()
      };
      break;
    }
  }
  
  if (!matched || matched.monto <= 0 || matched.plazo <= 0) return;
  
  if (kCuota < 1) kCuota = 1;
  if (kCuota > matched.plazo) kCuota = matched.plazo;
  
  var sim = calcularSimulacionAbono(
    matched.monto,
    matched.tasa,
    matched.plazo,
    matched.cuota,
    kCuota,
    pagoTotal
  );
  
  // Actualizar Tarjeta Escenario A
  sheet.getRange("F6").setValue(sim.cuotaOrig).setNumberFormat("$#,##0");
  sheet.getRange("F7").setValue(sim.optA.totalMeses + " meses").setHorizontalAlignment("right");
  sheet.getRange("F8").setValue(sim.optA.ahorroMeses + " meses").setHorizontalAlignment("right");
  sheet.getRange("F9").setValue(sim.optA.totalInteres).setNumberFormat("$#,##0");
  sheet.getRange("F10").setValue(sim.optA.ahorroInteres).setNumberFormat("$#,##0");
  
  // Actualizar Tarjeta Escenario B
  sheet.getRange("I6").setValue(sim.optB.totalMeses + " meses").setHorizontalAlignment("right");
  sheet.getRange("I7").setValue(sim.optB.nuevaCuota).setNumberFormat("$#,##0");
  sheet.getRange("I8").setValue(sim.optB.ahorroCuotaMensual).setNumberFormat("$#,##0");
  sheet.getRange("I9").setValue(sim.optB.totalInteres).setNumberFormat("$#,##0");
  sheet.getRange("I10").setValue(sim.optB.ahorroInteres).setNumberFormat("$#,##0");
  
  // Construir mensaje de WhatsApp
  function fmtCop(v) {
    return "$" + Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }
  
  var msg = " Hola *" + matched.nombre + "*,\n\n" +
    "Hemos registrado tu pago de *" + fmtCop(pagoTotal) + "* para el crédito (ID #" + id + ").\n" +
    "Al abonar más de tu cuota ordinaria (" + fmtCop(sim.cuotaOrig) + "), tienes dos opciones para aplicar el beneficio a capital:\n\n" +
    "[A] *OPCIÓN A: REDUCIR PLAZO (Mantener Cuota)*\n" +
    "- Tu cuota sigue igual en: *" + fmtCop(sim.cuotaOrig) + "*\n" +
    "- Terminas de pagar en *" + sim.optA.totalMeses + " meses* (te ahorras *" + sim.optA.ahorroMeses + " meses*).\n" +
    "- Ahorro total en intereses: *" + fmtCop(sim.optA.ahorroInteres) + "*.\n\n" +
    "[B] *OPCIÓN B: REDUCIR CUOTA (Mantener Plazo)*\n" +
    "- Tu cuota mensual baja a: *" + fmtCop(sim.optB.nuevaCuota) + "* (te ahorras *" + fmtCop(sim.optB.ahorroCuotaMensual) + "* cada mes).\n" +
    "- Mantienes el plazo de *" + sim.optB.totalMeses + " meses*.\n" +
    "- Ahorro total en intereses: *" + fmtCop(sim.optB.ahorroInteres) + "*.\n\n" +
    " *¿Cuál de las dos opciones prefieres que apliquemos a tu crédito?* Quedamos atentos para confirmarte tu nueva tabla.";
  
  sheet.getRange("E14").setValue(msg);
}

/**
 * APLICAR DEFINITIVAMENTE EL ABONO EXTRAORDINARIO AL CRÉDITO
 */
function aplicarAbonoExtraordinario() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var ui = SpreadsheetApp.getUi();
  
  var sheet = getSheetAbonos(ss);
  if (!sheet) {
    ui.alert("[!] Error: No se encontró la pestaña del Asistente ('ABONOS A CAPITAL' o 'ABONOS EXTRAORDINARIOS').");
    return;
  }
  
  var id = parseInt(sheet.getRange("C6").getValue());
  if (isNaN(id) || id <= 0) {
    ui.alert("[!] Por favor ingrese un ID de crédito válido en la celda C6.");
    return;
  }
  
  var kCuota = parseInt(sheet.getRange("C18").getValue()) || 1;
  var pagoTotal = parseFloat(sheet.getRange("C19").getValue()) || 0;
  var fechaPagoRaw = sheet.getRange("C20").getValue();
  var fechaPagoStr = (fechaPagoRaw instanceof Date && !isNaN(fechaPagoRaw.getTime()))
    ? formatDateDDMMYYYY(fechaPagoRaw)
    : String(fechaPagoRaw || formatDateDDMMYYYY(new Date())).trim();
    
  var opcionElegida = String(sheet.getRange("C21").getValue() || "").trim();
  var optUpper = opcionElegida.toUpperCase();
  
  // Detección unívoca: verificar Opción B primero para evitar colisión con 'Mantener Plazo'
  var esOpcionB = (
    optUpper.indexOf("OPCIÓN B") !== -1 ||
    optUpper.indexOf("OPCION B") !== -1 ||
    optUpper.indexOf("REDUCIR CUOTA") !== -1 ||
    optUpper === "B" ||
    optUpper.indexOf("B:") === 0 ||
    optUpper.indexOf("B -") === 0 ||
    optUpper.indexOf("[B]") !== -1
  );
  
  var esOpcionA = !esOpcionB && (
    optUpper.indexOf("OPCIÓN A") !== -1 ||
    optUpper.indexOf("OPCION A") !== -1 ||
    optUpper.indexOf("REDUCIR PLAZO") !== -1 ||
    optUpper === "A" ||
    optUpper.indexOf("A:") === 0 ||
    optUpper.indexOf("A -") === 0 ||
    optUpper.indexOf("[A]") !== -1
  );
  
  if (!esOpcionA && !esOpcionB) {
    ui.alert("[!] Por favor seleccione en C21 la Opción elegida por el cliente (Opción A o B).");
    return;
  }
  
  var sheetFlujo = getSheetFlexible(ss, "FLUJO PRESTAMOS");
  var sheetAmort = getSheetFlexible(ss, "AMORTIZACIONES");
  
  if (!sheetFlujo) {
    ui.alert("[!] Error: No se encontró la pestaña 'FLUJO PRESTAMOS'.");
    return;
  }
  
  var lastRowFlujo = sheetFlujo.getLastRow();
  var flujoData = sheetFlujo.getRange(2, 1, lastRowFlujo - 1, 12).getValues();
  var matched = null;
  var rowFlujoIdx = -1;
  
  for (var i = 0; i < flujoData.length; i++) {
    if (parseInt(flujoData[i][0]) === id) {
      rowFlujoIdx = i + 2;
      var rawTasa = parseFloat(flujoData[i][4]) || 0;
      matched = {
        rowIdx: rowFlujoIdx,
        id: id,
        nombre: String(flujoData[i][1] || "").trim(),
        tipo: String(flujoData[i][2] || "").trim(),
        monto: parseFloat(flujoData[i][3]) || 0,
        tasa: (rawTasa > 1) ? (rawTasa / 100.0) : rawTasa,
        plazo: parseInt(flujoData[i][5]) || 0,
        cuota: parseFloat(flujoData[i][6]) || 0,
        abonos: parseFloat(flujoData[i][9]) || 0,
        estado: String(flujoData[i][11] || "").trim()
      };
      break;
    }
  }
  
  if (!matched) {
    ui.alert("[!] No se encontró el crédito con ID #" + id + " en 'FLUJO PRESTAMOS'.");
    return;
  }
  
  if (pagoTotal <= 0) {
    ui.alert("[!] Ingrese un valor pagado mayor a cero en la celda C19.");
    return;
  }
  
  var sim = calcularSimulacionAbono(
    matched.monto,
    matched.tasa,
    matched.plazo,
    matched.cuota,
    kCuota,
    pagoTotal
  );
  
  function fmtCop(v) {
    return "$" + Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  }
  
  var detalleOpcion = esOpcionA
    ? "[A] OPCIÓN A (Reducir Plazo):\n" +
      "- Cuota Fija: Se mantiene en " + fmtCop(sim.cuotaOrig) + "\n" +
      "- Nuevo Plazo: " + sim.optA.totalMeses + " meses (Ahorro: " + sim.optA.ahorroMeses + " meses)\n" +
      "- Ahorro en intereses: " + fmtCop(sim.optA.ahorroInteres)
    : "[B] OPCIÓN B (Reducir Cuota):\n" +
      "- Nueva Cuota Mensual: " + fmtCop(sim.optB.nuevaCuota) + " (Baja " + fmtCop(sim.optB.ahorroCuotaMensual) + "/mes)\n" +
      "- Plazo: Se mantiene en " + sim.optB.totalMeses + " meses\n" +
      "- Ahorro en intereses: " + fmtCop(sim.optB.ahorroInteres);
  
  // Evitar doble conteo si el tesorero ya había registrado este pago en la columna Abonos (Col J)
  var esperadoSiYaIncluido = (kCuota - 1) * matched.cuota + pagoTotal;
  var yaIncluidoEnAbonos = false;
  if (Math.abs(matched.abonos - esperadoSiYaIncluido) < 50 || 
      (kCuota === 1 && Math.abs(matched.abonos - pagoTotal) < 50)) {
    yaIncluidoEnAbonos = true;
  }
  var nuevosAbonosAcumulados = yaIncluidoEnAbonos ? matched.abonos : (matched.abonos + pagoTotal);

  var confirm = ui.alert(
    "Confirmar Aplicación de Abono Extraordinario",
    "¿Desea confirmar y aplicar este pago extraordinario al sistema?\n\n" +
    "- Participante: " + matched.nombre + " (ID #" + id + ")\n" +
    "- Cuota de aplicación: #" + kCuota + " (Fecha: " + fechaPagoStr + ")\n" +
    "- Valor Total Pagado: " + fmtCop(pagoTotal) + "\n" +
    "- Abono Neto a Capital: " + fmtCop(sim.abonoKTotal) + "\n" +
    "- Nuevo Saldo de Capital: " + fmtCop(sim.saldoPost) + "\n" +
    "- Abonos en FLUJO PRESTAMOS: " + fmtCop(matched.abonos) + 
    (yaIncluidoEnAbonos ? " (Ya incluía este abono)" : " -> Pasa a " + fmtCop(nuevosAbonosAcumulados)) + "\n\n" +
    detalleOpcion + "\n\n" +
    "Efectos al confirmar:\n" +
    "1. Se actualizarán intereses, cuota/plazo y abonos en FLUJO PRESTAMOS.\n" +
    "2. Se reconstruirá la tabla de cuotas en AMORTIZACIONES.\n" +
    "3. El Dashboard Web y WhatsApp reflejarán la nueva proyección al instante.",
    ui.ButtonSet.YES_NO
  );
  
  if (confirm !== ui.Button.YES) {
    ui.alert("Operación cancelada. No se realizaron cambios.");
    return;
  }
  
  // 1. ACTUALIZAR FILA EN 'FLUJO PRESTAMOS'
  var nuevoInteres = esOpcionA ? sim.optA.totalInteres : sim.optB.totalInteres;
  var nuevoPlazo = esOpcionA ? sim.optA.totalMeses : matched.plazo;
  var nuevaCuota = esOpcionA ? matched.cuota : sim.optB.nuevaCuota;
  var nuevoTotalPagar = matched.monto + nuevoInteres;
  
  // Col F (6): Meses
  sheetFlujo.getRange(rowFlujoIdx, 6).setValue(nuevoPlazo);
  // Col G (7): Cuota Fija
  sheetFlujo.getRange(rowFlujoIdx, 7).setValue(Math.round(nuevaCuota * 100) / 100);
  // Col H (8): Total Interés
  sheetFlujo.getRange(rowFlujoIdx, 8).setValue(Math.round(nuevoInteres * 100) / 100);
  // Col I (9): Total a Pagar
  sheetFlujo.getRange(rowFlujoIdx, 9).setValue(Math.round(nuevoTotalPagar * 100) / 100);
  // Col J (10): Abonos
  sheetFlujo.getRange(rowFlujoIdx, 10).setValue(Math.round(nuevosAbonosAcumulados * 100) / 100);
  
  // Reasegurar fórmulas de columnas K, L, M para esta fila
  sheetFlujo.getRange(rowFlujoIdx, 11).setFormula("=I" + rowFlujoIdx + "-J" + rowFlujoIdx);
  sheetFlujo.getRange(rowFlujoIdx, 12).setFormula(
    '=IF(ISBLANK(A' + rowFlujoIdx + '), "", IF(K' + rowFlujoIdx + '<=5, "Cancelado", "Activo"))'
  );
  var condCancel = 'REGEXMATCH(UPPER(L' + rowFlujoIdx + '), "CANCEL|PAGAD|FINALIZ")';
  var condSaldoK = 'AND(ISNUMBER(K' + rowFlujoIdx + '), K' + rowFlujoIdx + '<=5)';
  var calcProporcional = 'IF(I' + rowFlujoIdx + '>0, MIN(H' + rowFlujoIdx + ', ROUND(J' + rowFlujoIdx + ' * (H' + rowFlujoIdx + ' / I' + rowFlujoIdx + '), 2)), 0)';
  sheetFlujo.getRange(rowFlujoIdx, 13).setFormula(
    '=IF(ISBLANK(A' + rowFlujoIdx + '), "", IF(OR(' + condCancel + ', ' + condSaldoK + '), H' + rowFlujoIdx + ', ' + calcProporcional + '))'
  );
  
  colorearFlujoPrestamos();
  
  // 2. ACTUALIZAR TABLA EN 'AMORTIZACIONES'
  var scheduleChosen = esOpcionA ? sim.optA.schedule : sim.optB.schedule;
  reconstruirTablaAmortizacionConAbono(sheetAmort, matched, kCuota, fechaPagoStr, scheduleChosen, nuevoInteres);
  
  // 3. Notificación de éxito
  ui.alert(
    "[OK] ¡Abono Extraordinario Aplicado con Éxito!\n\n" +
    "El crédito de " + matched.nombre + " ha sido actualizado.\n" +
    "- Nuevo Saldo Pendiente: " + fmtCop(Math.max(0, nuevoTotalPagar - nuevosAbonosAcumulados)) + "\n" +
    (esOpcionA
      ? "- Nuevo Plazo: " + nuevoPlazo + " meses (Se ahorró " + sim.optA.ahorroMeses + " meses)."
      : "- Nueva Cuota Mensual: " + fmtCop(nuevaCuota) + " (Baja " + fmtCop(sim.optB.ahorroCuotaMensual) + " cada mes).") + "\n\n" +
    "El mensaje de WhatsApp con la nueva liquidación ya está listo en el Asistente para compartirlo."
  );
}

/**
 * RECONSTRUIR LA TABLA DE AMORTIZACIÓN EN 'AMORTIZACIONES' CON EL NUEVO CRONOGRAMA
 */
function reconstruirTablaAmortizacionConAbono(sheetAmort, matchedLoan, kCuota, fechaPagoStr, schedule, nuevoInteresTotal) {
  if (!sheetAmort) return;
  
  var lastRowAmort = sheetAmort.getLastRow();
  if (lastRowAmort < 1) return;
  
  var amortValues = sheetAmort.getRange(1, 1, lastRowAmort, 5).getValues();
  var targetHeaderRow = -1;
  var targetEndRow = -1;
  var cleanTargetName = cleanPersonNameHelper(matchedLoan.nombre);
  
  // Buscar bloque de la tabla en AMORTIZACIONES
  var r = 0;
  var blockIdx = 0;
  while (r < amortValues.length) {
    var vColA = String(amortValues[r][0] || "").trim();
    var vColB = String(amortValues[r][1] || "").trim().toUpperCase();
    
    if (vColB === "CUOTA") {
      blockIdx++;
      var hRow = r + 1; // 1-indexed
      var idMatch = vColA.match(/#\s*(\d+)/);
      var blockId = idMatch ? parseInt(idMatch[1]) : null;
      var cleanHeader = cleanPersonNameHelper(vColA);
      
      // Fin del bloque actual
      var endPay = r + 2;
      while (endPay < amortValues.length) {
        var nextA = String(amortValues[endPay][0] || "").trim();
        var nextB = String(amortValues[endPay][1] || "").trim().toUpperCase();
        if ((nextA === "" && nextB === "") || nextB === "CUOTA" || nextA.indexOf("#") === 0) {
          break;
        }
        endPay++;
      }
      
      var isMatch = false;
      if (blockId !== null && blockId === matchedLoan.id) {
        isMatch = true;
      } else if (cleanHeader !== "" && (cleanHeader === cleanTargetName || cleanHeader.indexOf(cleanTargetName) !== -1 || cleanTargetName.indexOf(cleanHeader) !== -1)) {
        isMatch = true;
      } else if (blockId === null && cleanHeader === "" && blockIdx === matchedLoan.id) {
        // Bloques antiguos que solo tenían "#" y cuyo orden secuencial corresponde al ID del préstamo
        isMatch = true;
      }

      if (isMatch) {
        targetHeaderRow = hRow;
        targetEndRow = endPay; // 0-indexed en array, equivale a la última fila de datos (1-indexed sería endPay)
        break;
      }
      
      r = endPay;
    } else {
      r++;
    }
  }
  
  var headerNombre = "# " + matchedLoan.id + " - " + matchedLoan.nombre + " (" + matchedLoan.tipo.toUpperCase() + ")";
  
  // Si no se encontró tabla previa, se agrega al final
  if (targetHeaderRow === -1) {
    var appendRowStart = sheetAmort.getLastRow() + 2;
    sheetAmort.getRange(appendRowStart, 1, 1, 5).setValues([[headerNombre, "CUOTA", "ABONO A K", "INTERESES", "SALDO"]]);
    sheetAmort.getRange(appendRowStart + 1, 1, 1, 5).setValues([[fechaPagoStr, 0, 0, 0, matchedLoan.monto]]);
    targetHeaderRow = appendRowStart;
    targetEndRow = appendRowStart + 1;
  }
  
  // Guardar fechas existentes para no perderlas
  var fechasCuotas = [];
  var fechaDesembolso = fechaPagoStr;
  try {
    var desembolsoCell = sheetAmort.getRange(targetHeaderRow + 1, 1).getValue();
    if (desembolsoCell) fechaDesembolso = formatDateDDMMYYYY(desembolsoCell);
    for (var f = targetHeaderRow + 2; f <= targetEndRow; f++) {
      var dVal = sheetAmort.getRange(f, 1).getValue();
      fechasCuotas.push(dVal ? formatDateDDMMYYYY(dVal) : "");
    }
  } catch (e) {}
  
  // Construir filas de la nueva tabla
  var rowsToWrite = [];
  rowsToWrite.push([fechaDesembolso, 0, 0, 0, matchedLoan.monto]);
  
  for (var s = 0; s < schedule.length; s++) {
    var cuotaObj = schedule[s];
    var cIndex = s + 1;
    var fechaStr = (cIndex === kCuota) ? fechaPagoStr : (fechasCuotas[s] || ("Cuota " + cIndex));
    rowsToWrite.push([
      fechaStr,
      Math.round(cuotaObj.valor * 100) / 100,
      Math.round(cuotaObj.abonoK * 100) / 100,
      Math.round(cuotaObj.interes * 100) / 100,
      Math.max(0, Math.round(cuotaObj.saldo * 100) / 100)
    ]);
  }
  
  // Fila de suma de intereses
  rowsToWrite.push(["", "", "", Math.round(nuevoInteresTotal * 100) / 100, ""]);
  
  // Asegurar encabezado
  sheetAmort.getRange(targetHeaderRow, 1, 1, 5).setValues([[headerNombre, "CUOTA", "ABONO A K", "INTERESES", "SALDO"]]);
  sheetAmort.getRange(targetHeaderRow, 1, 1, 5)
    .setBackground("#1e3a8a")
    .setFontColor("#ffffff")
    .setFontWeight("bold")
    .setHorizontalAlignment("center");
  
  // Escribir datos
  var startDataRow = targetHeaderRow + 1;
  var oldRowsCount = targetEndRow - startDataRow + 1;
  var newRowsCount = rowsToWrite.length;
  
  // Ajustar filas si la nueva tabla es más corta o más larga
  if (oldRowsCount > newRowsCount) {
    sheetAmort.getRange(startDataRow + newRowsCount, 1, oldRowsCount - newRowsCount, 5).clearContent().clearFormat();
  }
  
  sheetAmort.getRange(startDataRow, 1, newRowsCount, 5).setValues(rowsToWrite);
  
  // Formato monetario en columnas B a E
  sheetAmort.getRange(startDataRow, 2, newRowsCount, 4).setNumberFormat("$#,##0.00").setHorizontalAlignment("right");
  sheetAmort.getRange(startDataRow, 1, newRowsCount, 1).setHorizontalAlignment("left");
  
  // Estilo fila desembolso
  sheetAmort.getRange(startDataRow, 1, 1, 5).setBackground("#e6f4ea").setFontWeight("bold");
  // Estilo fila cuota con abono extraordinario
  if (kCuota >= 1 && kCuota <= schedule.length) {
    sheetAmort.getRange(startDataRow + kCuota, 1, 1, 5).setBackground("#fef08a").setFontWeight("bold");
  }
}

/**
 * ============================================================================
 * LIQUIDADOR ANUAL DE UTILIDADES (CORTE 31 DE OCTUBRE)
 * Distribuye:
 * 1. Intereses cobrados por % de ahorro al corte del 31 de octubre.
 * 2. Utilidad de eventos y rifas según casillas de verificación de logística.
 * ============================================================================
 */
function crearPestanaLiquidadorAnual() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sheetName = "LIQUIDADOR ANUAL 2026";
  var sheet = ss.getSheetByName(sheetName);
  
  if (!sheet) {
    sheet = ss.insertSheet(sheetName);
    sheet.setTabColor("#2563eb");
  }
  
  // Limpiar contenido previo para reconstruir ordenado
  sheet.clear();
  sheet.clearFormats();
  
  // 1. TÍTULO Y SUBTÍTULO
  sheet.getRange("B2:M2").merge();
  sheet.getRange("B2").setValue("FONDO DE AHORRO AMIGOS DE LA MESA — LIQUIDADOR ANUAL DE UTILIDADES")
    .setBackground("#1e3a8a")
    .setFontColor("#ffffff")
    .setFontSize(14)
    .setFontWeight("bold")
    .setHorizontalAlignment("center")
    .setVerticalAlignment("middle");
  sheet.setRowHeight(2, 35);
  
  sheet.getRange("B3:M3").merge();
  sheet.getRange("B3").setValue("Reparto Equitativo de Excedentes e Intereses — Corte Oficial al 31 de Octubre de 2026")
    .setBackground("#0f172a")
    .setFontColor("#94a3b8")
    .setFontSize(10)
    .setFontStyle("italic")
    .setHorizontalAlignment("center")
    .setVerticalAlignment("middle");
  sheet.setRowHeight(3, 22);
  
  // 2. PARÁMETROS: TARJETA 1 - BOLSA DE INTERESES (B5:D9)
  sheet.getRange("B5:D5").merge();
  sheet.getRange("B5").setValue("1. BOLSA DE INTERESES DE CRÉDITOS")
    .setBackground("#2563eb")
    .setFontColor("#ffffff")
    .setFontSize(10)
    .setFontWeight("bold")
    .setHorizontalAlignment("center");
    
  sheet.getRange("B6:C6").merge().setValue("Total Intereses Cobrados (Bruto):");
  sheet.getRange("D6").setFormula("='RESUMEN GENERAL'!C6").setNumberFormat("$#,##0.00").setFontWeight("bold");
  
  sheet.getRange("B7:C7").merge().setValue("(-) Intereses Pagados a Retirados:");
  sheet.getRange("D7").setValue(-37522.40).setNumberFormat("$#,##0.00").setFontColor("#dc2626");
  
  sheet.getRange("B8:C8").merge().setValue("(=) BOLSA NETA INTERESES A REPARTIR:");
  sheet.getRange("D8").setFormula("=D6+D7").setNumberFormat("$#,##0.00").setFontWeight("bold").setFontColor("#1e3a8a");
  sheet.getRange("B8:D8").setBackground("#dbeafe");
  
  sheet.getRange("B9:C9").merge().setValue("Total Ahorros Socios Activos (31-Oct):");
  sheet.getRange("D9").setFormula("=C32").setNumberFormat("$#,##0").setFontWeight("bold");
  sheet.getRange("B6:C9").setFontSize(9);
  sheet.getRange("D6:D9").setHorizontalAlignment("right");
  
  // PARÁMETROS: TARJETA 2 - EVENTOS Y RIFAS (E5:I9)
  sheet.getRange("F5:I5").merge();
  sheet.getRange("F5").setValue("2. CONTROL DE ACTIVIDADES Y EVENTOS")
    .setBackground("#7c3aed")
    .setFontColor("#ffffff")
    .setFontSize(10)
    .setFontWeight("bold")
    .setHorizontalAlignment("center");
    
  sheet.getRange("E6").setValue("Concepto:").setFontWeight("bold").setFontSize(8).setFontColor("#475569");
  sheet.getRange("E7").setValue("Utilidad Neta:").setFontWeight("bold").setFontSize(8).setFontColor("#475569");
  sheet.getRange("E8").setValue("Participantes:").setFontWeight("bold").setFontSize(8).setFontColor("#475569");
  sheet.getRange("E9").setValue("Cuota x Persona:").setFontWeight("bold").setFontSize(8).setFontColor("#047857");
  
  var evCols = [
    {col: "F", name: "Rifa 1 (11-Abr)", val: 1500000},
    {col: "G", name: "Rifa 2 (05-Sep)", val: 1500000},
    {col: "H", name: "Asado 1 (10-Oct)", val: 285000},
    {col: "I", name: "Asado 2 (31-Oct)", val: 190000}
  ];
  
  evCols.forEach(function(ev) {
    sheet.getRange(ev.col + "6").setValue(ev.name).setFontWeight("bold").setFontSize(9).setHorizontalAlignment("center");
    sheet.getRange(ev.col + "7").setValue(ev.val).setNumberFormat("$#,##0").setFontWeight("bold").setFontSize(9).setHorizontalAlignment("center");
    sheet.getRange(ev.col + "8").setFormula("=COUNTIF(" + ev.col + "15:" + ev.col + "31, TRUE)")
      .setFontWeight("bold").setFontColor("#7c3aed").setHorizontalAlignment("center");
    sheet.getRange(ev.col + "9").setFormula("=IF(" + ev.col + "8=0, 0, " + ev.col + "7/" + ev.col + "8)")
      .setNumberFormat("$#,##0").setFontWeight("bold").setFontColor("#047857").setBackground("#ecfdf5").setHorizontalAlignment("center");
  });
  
  // PARÁMETROS: TARJETA 3 - RESUMEN GENERAL (K5:M9)
  sheet.getRange("K5:M5").merge();
  sheet.getRange("K5").setValue("3. RESUMEN EXCEDENTES")
    .setBackground("#059669")
    .setFontColor("#ffffff")
    .setFontSize(10)
    .setFontWeight("bold")
    .setHorizontalAlignment("center");
    
  sheet.getRange("K6:L6").merge().setValue("Intereses Netos a Distribuir:");
  sheet.getRange("M6").setFormula("=D8").setNumberFormat("$#,##0.00").setFontWeight("bold").setHorizontalAlignment("right");
  
  sheet.getRange("K7:L7").merge().setValue("Total Eventos Realizados:");
  sheet.getRange("M7").setFormula("=SUM(F7:I7)").setNumberFormat("$#,##0").setFontWeight("bold").setHorizontalAlignment("right");
  
  sheet.getRange("K8:L8").merge().setValue("(-) Rifas ya Pagadas a Retirados:");
  sheet.getRange("M8").setValue(-200000).setNumberFormat("$#,##0").setFontColor("#dc2626").setHorizontalAlignment("right");
  
  sheet.getRange("K9:L9").merge().setValue("TOTAL EXCEDENTES NETOS:");
  sheet.getRange("M9").setFormula("=M6+M7+M8").setNumberFormat("$#,##0.00").setFontWeight("bold").setFontSize(10).setFontColor("#047857").setHorizontalAlignment("right");
  sheet.getRange("K9:M9").setBackground("#ecfdf5");
  sheet.getRange("K6:L9").setFontSize(9);
  
  // 3. ENCABEZADOS DE LA TABLA PRINCIPAL (Fila 14)
  var headers = [
    ["#", 35],
    ["Socio Activo", 190],
    ["Ahorro al 31-Oct", 125],
    ["% Participación", 110],
    ["Intereses Ganados", 130],
    ["Rifa 1 (11-Abr)", 110],
    ["Rifa 2 (05-Sep)", 110],
    ["Asado 1 (10-Oct)", 115],
    ["Asado 2 (31-Oct)", 115],
    ["Utilidad Eventos", 125],
    ["Subtotal Bruto", 125],
    ["Deducciones", 100],
    ["NETO A PAGAR", 140]
  ];
  
  var colLetters = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M"];
  for (var i = 0; i < headers.length; i++) {
    var cL = colLetters[i];
    sheet.getRange(cL + "14").setValue(headers[i][0])
      .setBackground("#1e293b")
      .setFontColor("#ffffff")
      .setFontWeight("bold")
      .setFontSize(9)
      .setHorizontalAlignment("center")
      .setVerticalAlignment("middle")
      .setWrap(true);
    sheet.setColumnWidth(i + 1, headers[i][1]);
  }
  sheet.setRowHeight(14, 28);
  
  // Socios activos y sus filas exactas en CONTROL AHORRO
  var socios = [
    {nombre: "ESPERANZA PINILLA", rowCA: 5},
    {nombre: "TERESA PAEZ", rowCA: 6},
    {nombre: "NORALICE MENDOZA", rowCA: 7},
    {nombre: "LICETH BENAVIDES", rowCA: 8},
    {nombre: "ALBA PUENTES", rowCA: 9},
    {nombre: "CESAR PAEZ", rowCA: 11},
    {nombre: "ALEJANDRO BAUTISTA", rowCA: 12},
    {nombre: "ORLANDO TORRES", rowCA: 13},
    {nombre: "ANDRES HERNANDEZ", rowCA: 14},
    {nombre: "MARCOS SUAREZ", rowCA: 15},
    {nombre: "LUIS E MENDOZA", rowCA: 16},
    {nombre: "SERGIO NUÑEZ", rowCA: 17},
    {nombre: "JUAN C BAQUERO", rowCA: 18},
    {nombre: "DAVID L DIAZ", rowCA: 19},
    {nombre: "ANGELO MARTINEZ", rowCA: 20},
    {nombre: "YULI MENDEZ", rowCA: 22},
    {nombre: "YEFERSON BAQUERO", rowCA: 23}
  ];
  
  var startRow = 15;
  for (var sIdx = 0; sIdx < socios.length; sIdx++) {
    var r = startRow + sIdx;
    var s = socios[sIdx];
    
    sheet.getRange("A" + r).setValue(sIdx + 1).setHorizontalAlignment("center").setFontSize(9);
    sheet.getRange("B" + r).setValue(s.nombre).setFontWeight("bold").setFontSize(9);
    
    // Ahorro hasta 31 de Octubre (Cols C a U en CONTROL AHORRO)
    sheet.getRange("C" + r).setFormula("=SUM('CONTROL AHORRO'!C" + s.rowCA + ":U" + s.rowCA + ")")
      .setNumberFormat("$#,##0").setHorizontalAlignment("right").setFontSize(9);
      
    // % de Participación
    sheet.getRange("D" + r).setFormula("=C" + r + "/$C$32")
      .setNumberFormat("0.000%").setHorizontalAlignment("right").setFontSize(9);
      
    // Intereses ganados
    sheet.getRange("E" + r).setFormula("=D" + r + "*$D$8")
      .setNumberFormat("$#,##0.00").setHorizontalAlignment("right").setFontSize(9);
      
    // Utilidad Eventos
    sheet.getRange("J" + r).setFormula("=IF(F" + r + ", $F$9, 0) + IF(G" + r + ", $G$9, 0) + IF(H" + r + ", $H$9, 0) + IF(I" + r + ", $I$9, 0)")
      .setNumberFormat("$#,##0").setHorizontalAlignment("right").setFontSize(9);
      
    // Subtotal Bruto
    sheet.getRange("K" + r).setFormula("=E" + r + "+J" + r)
      .setNumberFormat("$#,##0.00").setHorizontalAlignment("right").setFontSize(9);
      
    // Deducciones
    sheet.getRange("L" + r).setValue(0).setNumberFormat("$#,##0").setHorizontalAlignment("right").setFontSize(9);
    
    // NETO A PAGAR
    sheet.getRange("M" + r).setFormula("=K" + r + "-L" + r)
      .setNumberFormat("$#,##0.00").setHorizontalAlignment("right").setFontWeight("bold").setFontSize(10)
      .setFontColor("#047857").setBackground("#ecfdf5");
      
    sheet.setRowHeight(r, 22);
  }
  
  // Insertar casillas de verificación interactivas en F15:I31
  sheet.getRange("F15:I31").insertCheckboxes();
  
  // Marcar por defecto TRUE en rifas a los que estaban activos y FALSE en asados
  for (var sIdx = 0; sIdx < socios.length; sIdx++) {
    var r = startRow + sIdx;
    if (socios[sIdx].rowCA <= 18) {
      sheet.getRange("F" + r).setValue(true);
      sheet.getRange("G" + r).setValue(true);
    } else {
      sheet.getRange("F" + r).setValue(false);
      sheet.getRange("G" + r).setValue(false);
    }
    sheet.getRange("H" + r).setValue(false);
    sheet.getRange("I" + r).setValue(false);
  }
  
  // FILA DE TOTALES (Fila 32)
  var totRow = 32;
  sheet.getRange("A" + totRow).setValue("");
  sheet.getRange("B" + totRow).setValue("TOTALES GENERALES").setFontWeight("bold").setHorizontalAlignment("center").setFontSize(9);
  sheet.getRange("C" + totRow).setFormula("=SUM(C15:C31)").setNumberFormat("$#,##0").setFontWeight("bold").setHorizontalAlignment("right");
  sheet.getRange("D" + totRow).setFormula("=SUM(D15:D31)").setNumberFormat("0.00%").setFontWeight("bold").setHorizontalAlignment("right");
  sheet.getRange("E" + totRow).setFormula("=SUM(E15:E31)").setNumberFormat("$#,##0.00").setFontWeight("bold").setHorizontalAlignment("right");
  
  sheet.getRange("F" + totRow).setFormula("=COUNTIF(F15:F31, TRUE)").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.getRange("G" + totRow).setFormula("=COUNTIF(G15:G31, TRUE)").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.getRange("H" + totRow).setFormula("=COUNTIF(H15:H31, TRUE)").setFontWeight("bold").setHorizontalAlignment("center");
  sheet.getRange("I" + totRow).setFormula("=COUNTIF(I15:I31, TRUE)").setFontWeight("bold").setHorizontalAlignment("center");
  
  sheet.getRange("J" + totRow).setFormula("=SUM(J15:J31)").setNumberFormat("$#,##0").setFontWeight("bold").setHorizontalAlignment("right");
  sheet.getRange("K" + totRow).setFormula("=SUM(K15:K31)").setNumberFormat("$#,##0.00").setFontWeight("bold").setHorizontalAlignment("right");
  sheet.getRange("L" + totRow).setFormula("=SUM(L15:L31)").setNumberFormat("$#,##0").setFontWeight("bold").setHorizontalAlignment("right");
  sheet.getRange("M" + totRow).setFormula("=SUM(M15:M31)").setNumberFormat("$#,##0.00").setFontWeight("bold").setFontSize(11)
    .setFontColor("#047857").setBackground("#ecfdf5").setHorizontalAlignment("right");
    
  sheet.getRange("A" + totRow + ":L" + totRow).setBackground("#f1f5f9");
  sheet.setRowHeight(totRow, 25);
  
  // Bordes elegantes
  sheet.getRange("A14:M32").setBorder(true, true, true, true, true, true, "#cbd5e1", SpreadsheetApp.BorderStyle.SOLID);
  sheet.getRange("A32:M32").setBorder(true, true, true, true, null, null, "#0f172a", SpreadsheetApp.BorderStyle.DOUBLE);
  
  SpreadsheetApp.getUi().alert("✅ Liquidador Anual 2026 generado con éxito en la pestaña 'LIQUIDADOR ANUAL 2026'.");
}


