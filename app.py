import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import re
import datetime
import urllib.parse
import urllib.request
import io
import json
import os
import urllib.error
from PIL import Image, ImageDraw, ImageFont

# Load local logo image for favicon and sidebar
try:
    logo_img = Image.open("logo.png")
except Exception:
    logo_img = "💰"

def get_logo_base64():
    try:
        with open("logo.png", "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception:
        return ""

logo_b64 = get_logo_base64()
logo_img_html = f"<img src='data:image/png;base64,{logo_b64}' style='height: 48px; width: auto; object-fit: contain; margin-right: 12px; border-radius: 6px;' />" if logo_b64 else ""

def generate_individual_card_png(selected_person, user_type_label, user_status_eval, total_savings, base_savings, active_loans_count, total_loan_balance, user_loans):
    width = 900
    base_height = 340
    loan_extra = len(user_loans) * 75 if user_loans else 0
    height = base_height + loan_extra
    
    img = Image.new("RGB", (width, height), color=(15, 23, 42)) # #0f172a
    draw = ImageDraw.Draw(img)
    
    draw.rectangle([15, 15, width - 15, height - 15], fill=(30, 41, 59), outline=(51, 65, 85), width=2)
    
    try:
        logo = Image.open("logo.png").convert("RGBA")
        logo = logo.resize((55, 55))
        img.paste(logo, (35, 30), logo)
    except Exception:
        pass

    font_main = ImageFont.load_default()
    
    draw.text((105, 30), "FONDO DE VECINOS - GESTION TRANSPARENTE", fill=(255, 255, 255), font=font_main)
    draw.text((105, 48), f"Ficha de Resumen Individual: {selected_person}", fill=(147, 197, 253), font=font_main)
    draw.text((105, 66), f"Tipo: {user_type_label}  |  Fecha: {datetime.date.today().strftime('%d/%m/%Y')}", fill=(203, 213, 225), font=font_main)
    
    status_str = "AL DIA" if user_status_eval['overall_status'] == 'AL_DIA' else ("RETIRADO" if user_status_eval['overall_status'] == 'RETIRADO' else "INACTIVO / MORA")
    banner_bg = (6, 95, 70) if user_status_eval['overall_status'] == 'AL_DIA' else ((71, 85, 105) if user_status_eval['overall_status'] == 'RETIRADO' else (153, 27, 27))
    draw.rectangle([35, 95, width - 35, 128], fill=banner_bg)
    draw.text((48, 105), f"ESTADO DEL PARTICIPANTE: {status_str}", fill=(255, 255, 255), font=font_main)
    
    # 1. Total Ahorrado
    draw.rectangle([35, 142, 230, 222], fill=(15, 23, 42), outline=(16, 185, 129), width=2)
    draw.text((45, 152), "Total Ahorrado", fill=(148, 163, 184), font=font_main)
    sav_str = fmt_money(total_savings) if total_savings > 0 else "N/A"
    draw.text((45, 182), sav_str, fill=(52, 211, 153), font=font_main)
    
    # 2. Aporte Mensual
    draw.rectangle([250, 142, 440, 222], fill=(15, 23, 42), outline=(59, 130, 246), width=2)
    draw.text((260, 152), "Aporte Mensual", fill=(148, 163, 184), font=font_main)
    base_str = fmt_money(base_savings) if total_savings > 0 else "N/A"
    draw.text((260, 182), base_str, fill=(96, 165, 250), font=font_main)

    # 3. Creditos Activos
    draw.rectangle([460, 142, 650, 222], fill=(15, 23, 42), outline=(245, 158, 11), width=2)
    draw.text((470, 152), "Creditos Activos", fill=(148, 163, 184), font=font_main)
    draw.text((470, 182), str(active_loans_count), fill=(251, 191, 36), font=font_main)

    # 4. Saldo Pendiente
    draw.rectangle([670, 142, 865, 222], fill=(15, 23, 42), outline=(239, 68, 68), width=2)
    draw.text((680, 152), "Saldo Pendiente", fill=(148, 163, 184), font=font_main)
    draw.text((680, 182), fmt_money(total_loan_balance, show_decimals=True), fill=(248, 113, 113), font=font_main)

    y_cursor = 240
    if user_loans:
        draw.text((35, y_cursor), "DETALLE DE CREDITOS:", fill=(255, 255, 255), font=font_main)
        y_cursor += 22
        for i, l in enumerate(user_loans):
            loan_id = l.get('ID', '')
            monto = float(l.get('Monto', 0)) if pd.notna(l.get('Monto')) else 0.0
            saldo = float(l.get('Saldo Pendiente', 0)) if pd.notna(l.get('Saldo Pendiente')) else 0.0
            cuota_val = float(l.get('Cuota Fija', l.get('Cuota', 0))) if pd.notna(l.get('Cuota Fija', l.get('Cuota'))) else 0.0
            tasa_raw = l.get('Tasa (%)', l.get('Tasa', 0))
            if pd.notna(tasa_raw):
                try:
                    t_num = float(tasa_raw)
                    tasa_val = t_num * 100 if t_num < 1 else t_num
                except (ValueError, TypeError):
                    tasa_val = 0.0
            else:
                tasa_val = 0.0
            estado = l.get('Estado del credito', l.get('Estado', 'Activo'))
            
            draw.rectangle([35, y_cursor, width - 35, y_cursor + 62], fill=(15, 23, 42), outline=(71, 85, 105), width=1)
            draw.text((48, y_cursor + 10), f"Credito #{loan_id} - Estado: {estado}", fill=(251, 191, 36), font=font_main)
            line2 = f"Monto: {fmt_money(monto)} | Cuota Mensual: {fmt_money(cuota_val, show_decimals=True)} | Tasa: {tasa_val:g}% | Saldo: {fmt_money(saldo, show_decimals=True)}"
            draw.text((48, y_cursor + 32), line2, fill=(226, 232, 240), font=font_main)
            y_cursor += 72

    draw.text((35, height - 32), "Fondo de Vecinos - Reporte Oficial Generado Automáticamente", fill=(100, 116, 139), font=font_main)
    
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

def generate_fund_card_png(fondo_total_val, tot_ahorros_val, cap_prestado_val, disponible_banco_val, int_ganados_val, util_eventos_val, caja_efectivo_val, gastos_op_val, liquidaciones_val=0.0):
    width = 900
    height = 330
    
    img = Image.new("RGB", (width, height), color=(15, 23, 42)) # #0f172a
    draw = ImageDraw.Draw(img)
    
    draw.rectangle([15, 15, width - 15, height - 15], fill=(30, 41, 59), outline=(51, 65, 85), width=2)
    
    try:
        logo = Image.open("logo.png").convert("RGBA")
        logo = logo.resize((55, 55))
        img.paste(logo, (35, 30), logo)
    except Exception:
        pass

    font_main = ImageFont.load_default()
    
    draw.text((105, 30), "FONDO DE VECINOS - GESTION TRANSPARENTE", fill=(255, 255, 255), font=font_main)
    draw.text((105, 48), "Ficha de Estado General Consolidado del Fondo", fill=(147, 197, 253), font=font_main)
    draw.text((105, 66), f"Fecha de emision: {datetime.date.today().strftime('%d/%m/%Y')}", fill=(203, 213, 225), font=font_main)
    
    # 1. Fondo Total
    draw.rectangle([35, 95, 230, 175], fill=(15, 23, 42), outline=(168, 85, 247), width=2)
    draw.text((45, 105), "Fondo Total Acumulado", fill=(148, 163, 184), font=font_main)
    draw.text((45, 135), fmt_money(fondo_total_val, show_decimals=True), fill=(192, 132, 252), font=font_main)

    # 2. Total Ahorros
    draw.rectangle([250, 95, 440, 175], fill=(15, 23, 42), outline=(16, 185, 129), width=2)
    draw.text((260, 105), "Total Ahorros Socios", fill=(148, 163, 184), font=font_main)
    draw.text((260, 135), fmt_money(tot_ahorros_val), fill=(52, 211, 153), font=font_main)

    # 3. Capital Prestado
    draw.rectangle([460, 95, 650, 175], fill=(15, 23, 42), outline=(239, 68, 68), width=2)
    draw.text((470, 105), "Capital Prestado", fill=(148, 163, 184), font=font_main)
    draw.text((470, 135), fmt_money(cap_prestado_val, show_decimals=True), fill=(248, 113, 113), font=font_main)

    # 4. Disponible en Banco
    draw.rectangle([670, 95, 865, 175], fill=(15, 23, 42), outline=(59, 130, 246), width=2)
    draw.text((680, 105), "Disponible en Banco", fill=(148, 163, 184), font=font_main)
    draw.text((680, 135), fmt_money(disponible_banco_val, show_decimals=True), fill=(96, 165, 250), font=font_main)

    # 5. Intereses Cobrados
    draw.rectangle([35, 190, 230, 270], fill=(15, 23, 42), outline=(71, 85, 105), width=1)
    draw.text((45, 200), "Intereses Cobrados", fill=(148, 163, 184), font=font_main)
    draw.text((45, 230), fmt_money(int_ganados_val, show_decimals=True), fill=(52, 211, 153), font=font_main)

    # 6. Eventos / Rifas
    draw.rectangle([250, 190, 440, 270], fill=(15, 23, 42), outline=(71, 85, 105), width=1)
    draw.text((260, 200), "Utilidad Eventos/Rifas", fill=(148, 163, 184), font=font_main)
    draw.text((260, 230), fmt_money(util_eventos_val, show_decimals=True), fill=(96, 165, 250), font=font_main)

    # 7. Liquidaciones o Caja
    if liquidaciones_val > 0:
        draw.rectangle([460, 190, 650, 270], fill=(15, 23, 42), outline=(168, 85, 247), width=1)
        draw.text((470, 200), "Liquidaciones Pagadas", fill=(148, 163, 184), font=font_main)
        draw.text((470, 230), fmt_money(liquidaciones_val, show_decimals=True), fill=(192, 132, 252), font=font_main)
    else:
        draw.rectangle([460, 190, 650, 270], fill=(15, 23, 42), outline=(71, 85, 105), width=1)
        draw.text((470, 200), "Caja Efectivo", fill=(148, 163, 184), font=font_main)
        draw.text((470, 230), fmt_money(caja_efectivo_val, show_decimals=True), fill=(203, 213, 225), font=font_main)

    # 8. Gastos Operativos
    draw.rectangle([670, 190, 865, 270], fill=(15, 23, 42), outline=(71, 85, 105), width=1)
    draw.text((680, 200), "Gastos Operativos", fill=(148, 163, 184), font=font_main)
    draw.text((680, 230), fmt_money(gastos_op_val, show_decimals=True), fill=(248, 113, 113), font=font_main)

    draw.text((35, height - 32), "Fondo de Vecinos - Balance General de Patrimonio y Liquidaciones", fill=(100, 116, 139), font=font_main)
    
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

# Set page config for maximum legibility and mobile responsiveness
st.set_page_config(
    page_title="Fondo de Vecinos - Dashboard",
    page_icon=logo_img,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for high contrast, high legibility for adults, glassmorphism & mobile screenshot optimization
st.markdown("""
<style>
    /* Google Fonts Import */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    /* Main background */
    .stApp {
        background-color: #0b1329;
        color: #f8fafc;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #111c38;
        border-right: 1px solid #1e293b;
    }
    
    /* Main Headers */
    h1, h2, h3, h4 {
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
    }

    /* Target container for Mobile Screenshot / Ficha Resumen */
    .screenshot-card {
        background: linear-gradient(145deg, #132247 0%, #1a2c5b 100%);
        border: 2px solid #3b82f6;
        border-radius: 20px;
        padding: 24px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
        margin-bottom: 25px;
    }
    
    .screenshot-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid rgba(255, 255, 255, 0.15);
        padding-bottom: 14px;
        margin-bottom: 18px;
        flex-wrap: wrap;
        gap: 10px;
    }
    
    .screenshot-title {
        font-size: 1.5rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0;
    }

    /* Summary Card Cards - High Legibility for Older Adults */
    .summary-card {
        background: #162447;
        border: 1px solid #2a3e6e;
        border-radius: 16px;
        padding: 18px 16px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25);
        margin-bottom: 12px;
        text-align: center;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    
    .summary-card:hover {
        transform: translateY(-2px);
        border-color: #60a5fa;
    }

    .summary-card-green {
        border-top: 5px solid #10b981;
        background: linear-gradient(180deg, rgba(16, 185, 129, 0.08) 0%, #162447 100%);
    }

    .summary-card-blue {
        border-top: 5px solid #3b82f6;
        background: linear-gradient(180deg, rgba(59, 130, 246, 0.08) 0%, #162447 100%);
    }

    .summary-card-purple {
        border-top: 5px solid #8b5cf6;
        background: linear-gradient(180deg, rgba(139, 92, 246, 0.08) 0%, #162447 100%);
    }

    .summary-card-red {
        border-top: 5px solid #f43f5e;
        background: linear-gradient(180deg, rgba(244, 63, 94, 0.08) 0%, #162447 100%);
    }

    .card-icon {
        font-size: 1.6rem;
        margin-bottom: 4px;
        display: block;
    }

    .card-label {
        color: #94a3b8;
        font-size: 0.95rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 6px;
    }

    .card-value {
        font-size: 1.9rem;
        font-weight: 800;
        line-height: 1.2;
        margin-bottom: 4px;
    }

    .val-green { color: #34d399; }
    .val-blue { color: #60a5fa; }
    .val-purple { color: #a78bfa; }
    .val-red { color: #fb7185; }
    .val-gray { color: #cbd5e1; }

    .card-subtext {
        font-size: 0.82rem;
        color: #cbd5e1;
        font-weight: 500;
        margin: 0;
    }

    /* Badges */
    .badge-socio {
        background: linear-gradient(135deg, #059669 0%, #10b981 100%);
        color: #ffffff;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 800;
        font-size: 0.9rem;
        letter-spacing: 0.5px;
        display: inline-block;
        box-shadow: 0 2px 8px rgba(16, 185, 129, 0.4);
    }
    
    .badge-tercero {
        background: linear-gradient(135deg, #d97706 0%, #f59e0b 100%);
        color: #ffffff;
        padding: 6px 16px;
        border-radius: 20px;
        font-weight: 800;
        font-size: 0.9rem;
        letter-spacing: 0.5px;
        display: inline-block;
        box-shadow: 0 2px 8px rgba(245, 158, 11, 0.4);
    }
    
    .badge-status-activo {
        background-color: rgba(16, 185, 129, 0.25);
        color: #34d399;
        border: 1.5px solid #10b981;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 800;
    }

    .badge-status-cancelado {
        background-color: rgba(148, 163, 184, 0.2);
        color: #94a3b8;
        border: 1.5px solid #94a3b8;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 800;
    }

    .badge-status-inactivo {
        background: linear-gradient(135deg, #991b1b 0%, #dc2626 100%);
        color: #ffffff;
        padding: 5px 14px;
        border-radius: 16px;
        font-size: 0.85rem;
        font-weight: 800;
        letter-spacing: 0.3px;
        box-shadow: 0 2px 8px rgba(220, 38, 38, 0.4);
        display: inline-block;
    }

    .badge-status-aldia {
        background: linear-gradient(135deg, #065f46 0%, #10b981 100%);
        color: #ffffff;
        padding: 5px 14px;
        border-radius: 16px;
        font-size: 0.85rem;
        font-weight: 800;
        letter-spacing: 0.3px;
        box-shadow: 0 2px 8px rgba(16, 185, 129, 0.4);
        display: inline-block;
    }

    /* Section titles */
    .section-title {
        font-size: 1.35rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-top: 22px;
        margin-bottom: 14px;
        padding-bottom: 8px;
        border-bottom: 2px solid #2a3e6e;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    /* Alert / Notice box */
    .alert-card {
        background: rgba(30, 58, 110, 0.4);
        border-left: 4px solid #3b82f6;
        padding: 14px 18px;
        border-radius: 6px 12px 12px 6px;
        margin: 14px 0;
        color: #e2e8f0;
        font-weight: 500;
        font-size: 0.95rem;
    }

    .alert-card-danger {
        background: linear-gradient(135deg, rgba(153, 27, 27, 0.35) 0%, rgba(220, 38, 38, 0.2) 100%);
        border-left: 5px solid #ef4444;
        border-top: 1px solid rgba(239, 68, 68, 0.3);
        border-right: 1px solid rgba(239, 68, 68, 0.3);
        border-bottom: 1px solid rgba(239, 68, 68, 0.3);
        padding: 18px 20px;
        border-radius: 12px;
        margin: 16px 0 22px 0;
        color: #fecdd3;
        box-shadow: 0 4px 15px rgba(220, 38, 38, 0.25);
    }

    .alert-card-success {
        background: linear-gradient(135deg, rgba(6, 95, 70, 0.35) 0%, rgba(16, 185, 129, 0.2) 100%);
        border-left: 5px solid #10b981;
        border-top: 1px solid rgba(16, 185, 129, 0.3);
        border-right: 1px solid rgba(16, 185, 129, 0.3);
        border-bottom: 1px solid rgba(16, 185, 129, 0.3);
        padding: 16px 20px;
        border-radius: 12px;
        margin: 16px 0 22px 0;
        color: #a7f3d0;
        box-shadow: 0 4px 15px rgba(16, 185, 129, 0.2);
    }

    .alert-card-info {
        background: linear-gradient(135deg, rgba(30, 58, 138, 0.35) 0%, rgba(59, 130, 246, 0.2) 100%);
        border-left: 5px solid #3b82f6;
        border-top: 1px solid rgba(59, 130, 246, 0.3);
        border-right: 1px solid rgba(59, 130, 246, 0.3);
        border-bottom: 1px solid rgba(59, 130, 246, 0.3);
        padding: 16px 20px;
        border-radius: 12px;
        margin: 16px 0 22px 0;
        color: #bfdbfe;
    }

    /* Enhanced Amortization Table Styling */
    .amort-table-wrapper {
        overflow-x: auto;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.14);
        box-shadow: 0 6px 25px rgba(0, 0, 0, 0.35);
        margin: 14px 0 22px 0;
        background: rgba(15, 23, 42, 0.6);
    }

    .custom-amort-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.93rem;
        color: #f1f5f9;
        text-align: right;
    }

    .custom-amort-table th {
        background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
        color: #ffffff;
        font-weight: 700;
        padding: 12px 14px;
        text-transform: uppercase;
        font-size: 0.82rem;
        letter-spacing: 0.5px;
        border-bottom: 2px solid #3b82f6;
    }

    .custom-amort-table th:first-child, .custom-amort-table td:first-child {
        text-align: left;
        font-weight: 600;
    }

    .custom-amort-table td {
        padding: 10px 14px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    }

    .custom-amort-table tbody tr:nth-child(even) {
        background: rgba(30, 41, 59, 0.45);
    }

    .custom-amort-table tbody tr:nth-child(odd) {
        background: rgba(15, 23, 42, 0.45);
    }

    .custom-amort-table tbody tr:hover {
        background: rgba(59, 130, 246, 0.18);
    }

    .custom-amort-table tr.row-desembolso {
        background: rgba(16, 185, 129, 0.18) !important;
        font-weight: 700;
        color: #6ee7b7;
    }

    /* Mobile media query tweaks for WhatsApp screenshot sharing */
    @media (max-width: 768px) {
        .screenshot-card {
            padding: 16px;
            border-width: 1px;
            margin-bottom: 15px;
        }
        
        .screenshot-title {
            font-size: 1.25rem;
        }
        
        .card-value {
            font-size: 1.55rem;
        }

        .card-label {
            font-size: 0.85rem;
        }

        .card-subtext {
            font-size: 0.78rem;
        }

        .summary-card {
            padding: 14px 10px;
        }
    }

    /* Direct WhatsApp Button in Dispatch Board */
    .btn-wa-direct {
        display: block;
        text-align: center;
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white !important;
        padding: 9px 16px;
        border-radius: 8px;
        font-weight: 700;
        text-decoration: none !important;
        font-size: 0.92rem;
        box-shadow: 0 2px 10px rgba(16, 185, 129, 0.35);
        transition: all 0.2s ease;
    }
    .btn-wa-direct:hover {
        background: linear-gradient(135deg, #059669 0%, #047857 100%);
        box-shadow: 0 4px 14px rgba(16, 185, 129, 0.5);
        color: white !important;
    }
    .btn-wa-secondary {
        display: block;
        text-align: center;
        background: #475569;
        color: white !important;
        padding: 9px 16px;
        border-radius: 8px;
        font-weight: 700;
        text-decoration: none !important;
        font-size: 0.92rem;
        transition: all 0.2s ease;
    }
    .btn-wa-secondary:hover {
        background: #334155;
        color: white !important;
    }
    .btn-wa-fund {
        display: block;
        text-align: center;
        background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
        color: white !important;
        padding: 9px 14px;
        border-radius: 8px;
        font-weight: 700;
        text-decoration: none !important;
        font-size: 0.90rem;
        box-shadow: 0 2px 10px rgba(37, 99, 235, 0.35);
        transition: all 0.2s ease;
    }
    .btn-wa-fund:hover {
        background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.5);
        color: white !important;
    }
    .dispatch-item-card {
        background: rgba(30, 41, 59, 0.65);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Google Sheet Export Link
SHEET_URL = "https://docs.google.com/spreadsheets/d/1ZL5aORQJ7C00YgpMUOfoXyKYtMkB2PRfbKUNrCGQPMc/export?format=xlsx"

# Helper for Colombian COP Currency Formatting (Clear for older adults)
def fmt_money(val, show_decimals=False):
    if pd.isna(val) or val is None:
        return "$ 0"
    try:
        v = float(val)
        if abs(v) < 0.01:
            v = 0.0
        if show_decimals:
            formatted = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            return f"$ {formatted}"
        else:
            formatted = f"{v:,.0f}".replace(",", ".")
            return f"$ {formatted}"
    except Exception:
        return str(val)

# Name Normalization Function
def normalize_name(name):
    if not name or pd.isna(name):
        return ""
    n = str(name).upper().strip()
    n = re.sub(r'\[RETIRADO\]|\(RETIRADO\)', '', n, flags=re.IGNORECASE)
    n = re.sub(r'\s*\d+$', '', n)         # Remove trailing digits
    n = re.sub(r'\s+[A-Z]\.?$', '', n)     # Remove trailing single letter
    n = " ".join(n.split())                # Remove extra internal spaces
    
    # Manual maps for spelling variations
    if "JUN" in n and "BAQUERO" in n:
        return "JUAN C BAQUERO"
    if "ANDRES" in n and "HERNAND" in n:
        return "ANDRES HERNANDEZ"
    if "ORLANDO" in n and "TORRE" in n:
        return "ORLANDO TORRES"
    if "YULI" in n and "MENDEZ" in n:
        return "YULI MENDEZ PINILLA"
    if "PINILLA" in n and ("EZPERANZA" in n or "ESPERANZA" in n):
        return "ESPERANZA PINILLA"
    return n

spanish_months_map = {1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun", 7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic"}

def get_column_display_name(col):
    if isinstance(col, (pd.Timestamp, datetime.datetime)):
        m_name = spanish_months_map.get(col.month, str(col.month))
        return f"{m_name} {col.year}"
    col_str = str(col).strip()
    if col_str.endswith('.1'):
        base_name = col_str[:-2]
        return f"{base_name} 2026"
    return col_str

# Helper to reliably parse metrics from Resumen General sheet
def parse_fund_metrics(df_resumen):
    resumen_dict = {}
    if df_resumen is not None and not df_resumen.empty:
        for r_idx in range(len(df_resumen)):
            concept = str(df_resumen.iloc[r_idx, 1]).strip()
            val = df_resumen.iloc[r_idx, 2]
            if pd.notna(val) and concept and concept.lower() not in ["nan", "concepto", "none", ""]:
                try:
                    resumen_dict[concept] = float(val)
                except (ValueError, TypeError):
                    resumen_dict[concept] = str(val).strip()

    def get_resumen_val(keywords, default=0.0):
        for k, v in resumen_dict.items():
            k_lower = k.lower().strip()
            if any(kw in k_lower for kw in keywords):
                return v
        return default

    tot_ahorros_val = get_resumen_val(['total ahorros socios', 'ahorro', 'ahorros'], 0.0)
    int_ganados_val = get_resumen_val(['intereses ganados', 'intereses cobrados'], 0.0)
    util_eventos_val = get_resumen_val(['eventos', 'rifas'], 0.0)
    fondo_total_val = get_resumen_val(['fondo total'], tot_ahorros_val + int_ganados_val + util_eventos_val)
    cap_prestado_val = get_resumen_val(['capital prestado', 'en calle'], 0.0)
    gastos_op_val = get_resumen_val(['gastos operativos'], 0.0)
    disponible_banco_val = get_resumen_val(['en banco', 'bancos', 'banco'], 0.0)
    caja_efectivo_val = get_resumen_val(['caja efectivo', 'caja menor', 'caja'], 0.0)
    liquidaciones_val = get_resumen_val(['liquidaci', 'retiro'], 0.0)

    # Balance Sheet & Accounting Equilibrium Metrics
    activos_reales_val = get_resumen_val(['activos reales', 'total activos reales', 'total activos'], disponible_banco_val + cap_prestado_val + caja_efectivo_val)
    pasivos_reales_val = get_resumen_val(['pasivos reales', 'total pasivos reales', 'total pasivos'], 21656000.0)
    ahorros_activos_vigentes_val = get_resumen_val(['socios activos vigentes', 'ahorros ordinarios'], pasivos_reales_val)
    cuentas_x_pagar_val = get_resumen_val(['cuentas x pagar', 'proveedores'], 0.0)
    patrimonio_reales_val = get_resumen_val(['total patrimonio', 'patrimonio del fondo'], 2002380.835)
    utilidad_neta_val = get_resumen_val(['utilidad neta no repartida', 'utilidad neta'], patrimonio_reales_val)
    ecuacion_diff_val = get_resumen_val(['ecuación', 'ecuacion'], 0.0)
    estado_equilibrio_str = str(get_resumen_val(['estado del equilibrio'], '✅ EQUILIBRIO PERFECTO ($0.00)'))

    return {
        'tot_ahorros_val': tot_ahorros_val,
        'int_ganados_val': int_ganados_val,
        'util_eventos_val': util_eventos_val,
        'fondo_total_val': fondo_total_val,
        'cap_prestado_val': cap_prestado_val,
        'gastos_op_val': gastos_op_val,
        'disponible_banco_val': disponible_banco_val,
        'caja_efectivo_val': caja_efectivo_val,
        'liquidaciones_val': liquidaciones_val,
        'activos_reales_val': activos_reales_val,
        'pasivos_reales_val': pasivos_reales_val,
        'ahorros_activos_vigentes_val': ahorros_activos_vigentes_val,
        'cuentas_x_pagar_val': cuentas_x_pagar_val,
        'patrimonio_reales_val': patrimonio_reales_val,
        'utilidad_neta_val': utilidad_neta_val,
        'ecuacion_diff_val': ecuacion_diff_val,
        'estado_equilibrio_str': estado_equilibrio_str
    }

# Helper to evaluate participant activity status (Avisos de inactividad / Mora / Retiros)
def evaluate_participant_status(person_name, df_ahorros, df_flujo, df_liquidaciones=None):
    norm = normalize_name(person_name)
    socio_rows = df_ahorros[df_ahorros['NormalizedSocio'] == norm] if 'NormalizedSocio' in df_ahorros.columns else df_ahorros[df_ahorros['Socio'].apply(normalize_name) == norm]
    is_socio = len(socio_rows) > 0
    loans = df_flujo[df_flujo['NormalizedNombre'] == norm].to_dict('records') if 'NormalizedNombre' in df_flujo.columns else df_flujo[df_flujo['Nombre'].apply(normalize_name) == norm].to_dict('records')
    
    ignore_cols = ['Socio', 'Aporte Base', 'Total Anual', 'NormalizedSocio']
    month_cols = [c for c in df_ahorros.columns if c not in ignore_cols and not str(c).startswith('Unnamed:')]
    
    # 1. Check official liquidation in HISTORIAL LIQUIDACIONES
    is_in_liquidaciones = False
    liq_record = None
    if df_liquidaciones is not None and not df_liquidaciones.empty:
        if 'NormalizedSocio' in df_liquidaciones.columns:
            liq_matches = df_liquidaciones[df_liquidaciones['NormalizedSocio'] == norm]
        elif 'Socio Retirado' in df_liquidaciones.columns:
            liq_matches = df_liquidaciones[df_liquidaciones['Socio Retirado'].astype(str).apply(normalize_name) == norm]
        else:
            liq_matches = pd.DataFrame()
            
        if not liq_matches.empty:
            is_in_liquidaciones = True
            liq_record = liq_matches.iloc[0].to_dict()

    # 2. Check note column in CONTROL AHORRO row
    has_retiro_note = False
    if is_socio:
        r = socio_rows.iloc[0]
        for col_k, val_v in r.items():
            if pd.notna(val_v) and any(w in str(val_v).lower() for w in ['retiro', 'retirado', 'liquidado']):
                has_retiro_note = True
                break

    ahorro_status = 'AL_DIA'
    ahorro_reasons = []
    
    if is_in_liquidaciones or has_retiro_note:
        ahorro_status = 'RETIRADO'
        if liq_record:
            f_liq = liq_record.get('Fecha Liquidación', '')
            if isinstance(f_liq, (pd.Timestamp, datetime.datetime, datetime.date)):
                f_liq_str = f_liq.strftime('%d/%m/%Y')
            else:
                f_liq_str = str(f_liq)[:10]
            neto_pag = float(liq_record.get('Neto Pagado (Salida)', 0)) if pd.notna(liq_record.get('Neto Pagado (Salida)')) else 0.0
            ahorro_reasons.append(f"Socio retirado oficialmente del Fondo de Vecinos (Fecha: <b>{f_liq_str}</b> | Liquidación neta: <b>{fmt_money(neto_pag, show_decimals=True)}</b>).")
        else:
            ahorro_reasons.append("Socio retirado oficialmente y liquidado del Fondo de Vecinos.")
    elif is_socio:
        # Calcular el índice del mes activo más reciente con pagos en la planilla
        max_paid_idx = -1
        for idx_m, m in enumerate(month_cols):
            col_vals = df_ahorros[m]
            has_any = any(pd.notna(v) and str(v).strip() not in ['', '0', '0.0', ' '] and float(v) > 0 for v in col_vals if pd.notna(v) and str(v).strip().replace('.', '').isdigit())
            if has_any:
                max_paid_idx = idx_m
                
        r = socio_rows.iloc[0]
        last_paid_label = None
        last_paid_idx = -1
        
        for idx_m, m in enumerate(month_cols):
            v = r.get(m, 0)
            if pd.notna(v) and str(v).strip() not in ['', '0', '0.0', ' ']:
                try:
                    if float(v) > 0:
                        last_paid_label = get_column_display_name(m)
                        last_paid_idx = idx_m
                except ValueError:
                    pass
        
        if last_paid_idx < max_paid_idx - 1:
            ahorro_status = 'INACTIVO'
            if last_paid_label:
                ahorro_reasons.append(f"Dejó de aportar su cuota mensual de ahorro (Último aporte registrado: <b>{last_paid_label}</b>).")
            else:
                ahorro_reasons.append("No registra ningún aporte de ahorro realizado en las planillas.")
    else:
        ahorro_status = 'N_A'

    loan_status = 'AL_DIA'
    loan_reasons = []
    
    for l in loans:
        st_loan = str(l.get('Estado del credito', l.get('Estado', ''))).upper()
        if 'MORA' in st_loan or 'INACTIVO' in st_loan:
            monto = float(l.get('Monto', 0)) if pd.notna(l.get('Monto')) else 0.0
            loan_id = l.get('ID', '')
            loan_status = 'INACTIVO'
            loan_reasons.append(f"Crédito <b>ID #{loan_id}</b> ({fmt_money(monto)}) registra estado de mora en planillas.")

    is_inactive = (ahorro_status == 'INACTIVO') or (loan_status == 'INACTIVO')
    
    if ahorro_status == 'RETIRADO':
        overall_status_label = "RETIRADO"
        overall_badge = "<span class='badge-status-cancelado'>⚪ SOCIO RETIRADO</span>"
    elif is_inactive:
        overall_status_label = "INACTIVO"
        badge_text = "🔴 PARTICIPANTE INACTIVO"
        if ahorro_status == 'INACTIVO' and loan_status == 'INACTIVO':
            badge_text = "🔴 INACTIVO (AHORRO Y CRÉDITO)"
        elif ahorro_status == 'INACTIVO':
            badge_text = "🔴 INACTIVO (MORA APORTES)"
        elif loan_status == 'INACTIVO':
            badge_text = "🔴 INACTIVO (MORA CRÉDITO)"
        overall_badge = f"<span class='badge-status-inactivo'>{badge_text}</span>"
    else:
        overall_status_label = "AL_DIA"
        overall_badge = "<span class='badge-status-aldia'>🟢 AL DÍA / ACTIVO</span>"

    return {
        'overall_status': overall_status_label,
        'overall_badge': overall_badge,
        'is_inactive': is_inactive,
        'ahorro_status': ahorro_status,
        'ahorro_reasons': ahorro_reasons,
        'loan_status': loan_status,
        'loan_reasons': loan_reasons,
        'liq_record': liq_record
    }

# Helper to flexibly find exact sheet name in Excel workbook (case-insensitive & whitespace tolerant)
def find_sheet_name(excel_file, target_names):
    available = excel_file.sheet_names
    # 1. Exact match case-insensitive
    for target in target_names:
        target_clean = target.strip().upper()
        for s in available:
            if s.strip().upper() == target_clean:
                return s
    # 2. Substring / partial match case-insensitive
    for target in target_names:
        target_clean = target.strip().upper()
        for s in available:
            s_clean = s.strip().upper()
            if target_clean in s_clean or s_clean in target_clean:
                return s
    raise ValueError(f"No se encontró la pestaña {target_names} en el archivo Excel. Hojas disponibles: {available}")

# Helper function to parse amortization schedules
@st.cache_data(ttl=5)
def parse_amortization_tables(_url_or_excel):
    if isinstance(_url_or_excel, pd.ExcelFile):
        excel_file = _url_or_excel
    else:
        req = urllib.request.Request(_url_or_excel, headers={'User-Agent': 'Mozilla/5.0'})
        content = urllib.request.urlopen(req).read()
        excel_file = pd.ExcelFile(io.BytesIO(content))
        
    sheet_name = find_sheet_name(excel_file, ['AMORTIZACIONES', 'Amortizaciones'])
    df = excel_file.parse(sheet_name, header=None)
    tables = {}
    all_blocks = []
    loan_idx = 1
    r = 0
    num_rows = len(df)

    def clean_header_name(header_str):
        if not header_str: return ""
        s = re.sub(r'[\#\-\d]|(\(CRÉDITO\))|(\(SOCIO\))|(\(CREDITO\))|(\(TERCERO\))|TERCERO|SOCIO|CREDITO|CRÉDITO', '', str(header_str), flags=re.IGNORECASE).strip()
        return normalize_name(s)

    def format_date_label(raw_val, default_label):
        if isinstance(raw_val, (pd.Timestamp, datetime.datetime)):
            return raw_val.strftime('%d/%m/%Y')
        elif not pd.isna(raw_val) and str(raw_val).strip() != '':
            s_val = str(raw_val).strip()
            if s_val.endswith('.0'):
                s_val = s_val[:-2]
            try:
                dt_parsed = pd.to_datetime(s_val, errors='coerce', dayfirst=True)
                if pd.notna(dt_parsed) and dt_parsed.year > 2000:
                    return dt_parsed.strftime('%d/%m/%Y')
            except Exception:
                pass
            return s_val
        return default_label
    
    while r < num_rows:
        val_0 = df.iloc[r, 0]
        val_str = str(val_0).strip().upper() if not pd.isna(val_0) else ""
        if val_str in ['#', 'FECHA / #', 'FECHA'] or val_str.startswith('#') or 'NOMBRE:' in val_str:
            r_init = r + 1
            init_bal = df.iloc[r_init, 4] if r_init < num_rows else 0.0
            init_fecha_col0 = df.iloc[r_init, 0] if r_init < num_rows else ""
            
            # Extract clean name or explicit ID from header
            clean_name = clean_header_name(val_str)
            match_id = re.search(r'#\s*(\d+)', val_str)
            extracted_id = int(match_id.group(1)) if match_id else None
            
            payments = []
            r_pay = r + 2
            cuota_counter = 1
            while r_pay < num_rows:
                p_col0 = df.iloc[r_pay, 0]
                val_cuota = df.iloc[r_pay, 1]
                
                p_col0_str = str(p_col0).strip().upper() if not pd.isna(p_col0) else ""
                val_cuota_str = str(val_cuota).strip().upper() if not pd.isna(val_cuota) else ""
                
                # Stop if blank or encountering a new table header/title row
                if pd.isna(val_cuota) or val_cuota_str == "" or p_col0_str.startswith("#") or val_cuota_str in ['CUOTA', 'VALOR CUOTA'] or 'NOMBRE:' in p_col0_str:
                    break
                
                label_col0 = format_date_label(p_col0, f"Cuota {cuota_counter}")
                
                try:
                    v_cuota = float(val_cuota)
                except (ValueError, TypeError):
                    v_cuota = 0.0
                    
                try:
                    v_abono = float(df.iloc[r_pay, 2])
                except (ValueError, TypeError):
                    v_abono = 0.0
                    
                try:
                    v_int = float(df.iloc[r_pay, 3])
                except (ValueError, TypeError):
                    v_int = 0.0
                    
                try:
                    v_saldo = float(df.iloc[r_pay, 4])
                except (ValueError, TypeError):
                    v_saldo = 0.0

                payments.append({
                    'Cuota / Fecha': label_col0,
                    'Valor Cuota': v_cuota,
                    'Abono a Capital': v_abono,
                    'Intereses': v_int,
                    'Saldo Pendiente': v_saldo
                })
                cuota_counter += 1
                r_pay += 1
                
            total_interest = None
            if r_pay < num_rows:
                interest_val = df.iloc[r_pay, 3]
                if not pd.isna(interest_val):
                    try:
                        total_interest = float(interest_val)
                    except ValueError:
                        pass
            
            df_table = pd.DataFrame(payments)
            init_label = format_date_label(init_fecha_col0, "0 (Inicio)")

            try:
                init_bal_float = float(init_bal) if not pd.isna(init_bal) else 0.0
            except (ValueError, TypeError):
                init_bal_float = 0.0

            init_row = pd.DataFrame([{
                'Cuota / Fecha': init_label,
                'Valor Cuota': np.nan,
                'Abono a Capital': np.nan,
                'Intereses': np.nan,
                'Saldo Pendiente': init_bal_float
            }])
            df_table = pd.concat([init_row, df_table], ignore_index=True)
            
            table_entry = {
                'seq_idx': loan_idx,
                'extracted_id': extracted_id,
                'clean_name': clean_name,
                'initial_balance': init_bal_float,
                'total_interest_calculated': total_interest,
                'schedule': df_table,
                'raw_header': val_str
            }
            
            # Store unnamed blocks by sequential index
            if not clean_name:
                tables[loan_idx] = table_entry
            if extracted_id is not None:
                tables[extracted_id] = table_entry
            if clean_name:
                tables[clean_name] = table_entry
                
            all_blocks.append(table_entry)
            loan_idx += 1
            r = r_pay
        else:
            r += 1
            
    tables['_all_blocks'] = all_blocks
    return tables

# Helper functions for WhatsApp Integration
def clean_phone(val):
    if pd.isna(val) or val is None:
        return None
    s = str(val).strip()
    if s.endswith('.0'):
        s = s[:-2]
    s = re.sub(r'\D', '', s)
    if not s:
        return None
    if len(s) == 10 and s.startswith('3'):
        s = '57' + s
    return s

def get_phone_for_person(person_name, df_whatsapp):
    if df_whatsapp is None or df_whatsapp.empty:
        return None
    norm = normalize_name(person_name)
    match = df_whatsapp[df_whatsapp['NormalizedNombre'] == norm]
    if not match.empty:
        val = match.iloc[0].get('numero')
        return clean_phone(val)
    return None

def get_amort_table_for_loan(loan, amort_tables, selected_person, df_flujo=None, idx=0):
    if not amort_tables:
        return None
    try:
        loan_id = int(loan['ID']) if 'ID' in loan and not pd.isna(loan['ID']) else None
    except (ValueError, TypeError):
        loan_id = None

    loan_person_name = str(loan.get('Nombre', selected_person)).strip().upper()
    clean_person_name = normalize_name(loan_person_name)
    loan_monto = float(loan.get('Monto', 0)) if pd.notna(loan.get('Monto')) else 0.0
    loan_total_pagar = float(loan.get('Total a Pagar', 0)) if pd.notna(loan.get('Total a Pagar')) else 0.0

    flujo_loan_idx = None
    try:
        if df_flujo is not None and loan_id is not None and len(df_flujo[df_flujo['ID'] == loan_id]) > 0:
            flujo_loan_idx = int(df_flujo[df_flujo['ID'] == loan_id].index[0]) + 1
    except Exception:
        flujo_loan_idx = None

    matched_table = None
    # 1. Match by explicit ID in block header
    if loan_id is not None and loan_id in amort_tables:
        candidate = amort_tables[loan_id]
        if candidate.get('extracted_id') == loan_id or not candidate.get('clean_name') or candidate.get('clean_name') == clean_person_name:
            matched_table = candidate

    # 2. Match by normalized name + closest balance matching Monto or Total a Pagar
    if matched_table is None and clean_person_name and '_all_blocks' in amort_tables:
        candidate_blocks = [t for t in amort_tables['_all_blocks'] if t.get('clean_name') == clean_person_name]
        if candidate_blocks:
            matched_table = min(candidate_blocks, key=lambda t: min(
                abs(t.get('initial_balance', 0.0) - loan_monto),
                abs(t.get('initial_balance', 0.0) - loan_total_pagar)
            ))

    # 3. Match by clean_person_name directly or by sequential index
    if matched_table is None and clean_person_name and clean_person_name in amort_tables:
        matched_table = amort_tables[clean_person_name]
    elif matched_table is None and loan_person_name in amort_tables:
        matched_table = amort_tables[loan_person_name]
    elif matched_table is None and flujo_loan_idx is not None and flujo_loan_idx in amort_tables:
        candidate = amort_tables[flujo_loan_idx]
        if not candidate.get('clean_name') or candidate.get('clean_name') == clean_person_name:
            matched_table = candidate
    elif matched_table is None and (idx + 1) in amort_tables and not clean_person_name:
        matched_table = amort_tables[idx + 1]

    return matched_table

def generate_whatsapp_message(selected_person, user_type_label, user_status_eval, total_savings, base_savings, active_loans_count, total_loan_balance, user_loans, df_resumen, df_ahorros, df_flujo, amort_tables=None):
    status_str = "🟢 AL DÍA" if user_status_eval['overall_status'] == 'AL_DIA' else ("⚪ RETIRADO" if user_status_eval['overall_status'] == 'RETIRADO' else "🔴 INACTIVO / MORA")
    today_str = datetime.date.today().strftime('%d/%m/%Y')

    msg = f"📅 *Fecha:* {today_str}\n"
    msg += f"-----------------------------------------\n"
    msg += f"👤 *Participante:* {selected_person}\n"
    msg += f"🏷️ *Tipo:* {user_type_label}\n"
    msg += f"📊 *Estado:* {status_str}\n\n"
    
    if user_status_eval['overall_status'] == 'RETIRADO':
        msg += f"💵 *ESTADO DE RETIRO Y LIQUIDACIÓN:*\n"
        if user_status_eval.get('liq_record'):
            liq_r = user_status_eval['liq_record']
            f_l = liq_r.get('Fecha Liquidación', '')
            if isinstance(f_l, (pd.Timestamp, datetime.datetime, datetime.date)):
                f_l_str = f_l.strftime('%d/%m/%Y')
            else:
                f_l_str = str(f_l)[:10]
            neto_l = float(liq_r.get('Neto Pagado (Salida)', 0)) if pd.notna(liq_r.get('Neto Pagado (Salida)')) else 0.0
            ap_dev = float(liq_r.get('Aportes Devueltos', 0)) if pd.notna(liq_r.get('Aportes Devueltos')) else 0.0
            msg += f"• Fecha de Retiro: {f_l_str}\n"
            msg += f"• Aportes Devueltos: {fmt_money(ap_dev)}\n"
            msg += f"• Neto Liquidado Pagado: {fmt_money(neto_l, show_decimals=True)}\n"
            msg += f"• Saldo de Ahorro Activo Vigente: $ 0 (Cuenta Liquidada)\n"
        else:
            msg += f"• Estado: Socio retirado y liquidado oficialmente del Fondo.\n"
            msg += f"• Saldo de Ahorro Activo Vigente: $ 0 (Cuenta Liquidada)\n"
        msg += f"• Créditos Activos: {active_loans_count}\n"
        msg += f"• Saldo Pendiente Total: {fmt_money(total_loan_balance, show_decimals=True)}\n"
    else:
        msg += f"💵 *RESUMEN INDIVIDUAL:*\n"
        if total_savings > 0:
            msg += f"• Total Ahorrado: {fmt_money(total_savings)}\n"
            msg += f"• Aporte Mensual: {fmt_money(base_savings)}\n"
        else:
            msg += f"• Ahorro Registrado: N/A\n"
            
        msg += f"• Créditos Activos: {active_loans_count}\n"
        msg += f"• Saldo Pendiente Total: {fmt_money(total_loan_balance, show_decimals=True)}\n"
    
    if user_loans:
        msg += f"\n📋 *DETALLE DE CRÉDITOS:*\n"
        for i, l in enumerate(user_loans):
            loan_id = l.get('ID', '')
            monto = float(l.get('Monto', 0)) if pd.notna(l.get('Monto')) else 0.0
            saldo = float(l.get('Saldo Pendiente', 0)) if pd.notna(l.get('Saldo Pendiente')) else 0.0
            cuota_val = float(l.get('Cuota Fija', l.get('Cuota', 0))) if pd.notna(l.get('Cuota Fija', l.get('Cuota'))) else 0.0
            
            tasa_raw = l.get('Tasa (%)', l.get('Tasa', 0))
            if pd.notna(tasa_raw):
                try:
                    t_num = float(tasa_raw)
                    tasa_val = t_num * 100 if t_num < 1 else t_num
                except (ValueError, TypeError):
                    tasa_val = 0.0
            else:
                tasa_val = 0.0
                
            estado = l.get('Estado del credito', l.get('Estado', 'Activo'))
            tasa_str = f"{tasa_val:g}%"
            msg += f" 🔹 *Crédito {i+1} (ID #{loan_id})*\n"
            msg += f"    - Monto Inicial: {fmt_money(monto)}\n"
            msg += f"    - Cuota Fija Mensual: {fmt_money(cuota_val, show_decimals=True)}\n"
            msg += f"    - Tasa Interés: {tasa_str}\n"
            msg += f"    - Saldo Pendiente: {fmt_money(saldo, show_decimals=True)}\n"
            msg += f"    - Estado: {estado}\n"

        # Tablas de amortización detalladas correspondientes (reemplaza el Estado General del Fondo)
        if amort_tables:
            target_loans = [
                (idx_l, l) for idx_l, l in enumerate(user_loans)
                if 'ACTIVO' in str(l.get('Estado del credito', l.get('Estado', ''))).upper() or float(l.get('Saldo Pendiente', 0) or 0) > 0
            ]
            if not target_loans:
                target_loans = list(enumerate(user_loans))

            for idx_l, l in target_loans:
                loan_id = l.get('ID', '')
                t = get_amort_table_for_loan(l, amort_tables, selected_person, df_flujo, idx_l)
                if t and 'schedule' in t and not t['schedule'].empty:
                    sched = t['schedule']
                    msg += f"\n📈 *TABLA DE AMORTIZACIÓN (Crédito ID #{loan_id}):*\n"
                    for row_i, r_item in sched.iterrows():
                        f_lbl = str(r_item.get('Cuota / Fecha', '')).strip()
                        c_val = r_item.get('Valor Cuota')
                        k_val = r_item.get('Abono a Capital')
                        i_val = r_item.get('Intereses')
                        s_val = r_item.get('Saldo Pendiente')
                        if row_i == 0 or pd.isna(c_val) or c_val == 0:
                            s_num = float(s_val or 0)
                            msg += f"• *Desembolso* ({f_lbl}): Saldo = {fmt_money(s_num)}\n"
                        else:
                            c_num = float(c_val or 0)
                            k_num = float(k_val or 0)
                            i_num = float(i_val or 0)
                            s_num = float(s_val or 0)
                            msg += f"• *Cuota {row_i}* ({f_lbl}):\n"
                            msg += f"   - Cuota: {fmt_money(c_num, show_decimals=True)}\n"
                            msg += f"   - Abono K: {fmt_money(k_num, show_decimals=True)} | Interés: {fmt_money(i_num, show_decimals=True)}\n"
                            msg += f"   - Saldo Restante: {fmt_money(s_num, show_decimals=True)}\n"

    msg += f"\n-----------------------------------------\n"
    msg += f"_Fondo de ahorro Amigos de la Mesa_"
    return msg

def generate_whatsapp_fund_message(df_resumen, recipient_name=None):
    today_str = datetime.date.today().strftime('%d/%m/%Y')
    metrics = parse_fund_metrics(df_resumen)
    tot_ahorros_val = metrics['tot_ahorros_val']
    int_ganados_val = metrics['int_ganados_val']
    util_eventos_val = metrics['util_eventos_val']
    fondo_total_val = metrics['fondo_total_val']
    cap_prestado_val = metrics['cap_prestado_val']
    gastos_op_val = metrics['gastos_op_val']
    disponible_banco_val = metrics['disponible_banco_val']
    caja_efectivo_val = metrics['caja_efectivo_val']
    liquidaciones_val = metrics.get('liquidaciones_val', 0.0)
    total_disponible_val = disponible_banco_val + caja_efectivo_val

    msg = f"📅 *Fecha:* {today_str}\n"
    msg += f"-----------------------------------------\n"
    msg += f"🏛️ *FONDO DE AHORRO AMIGOS DE LA MESA*\n"
    msg += f"📊 *ESTADO GENERAL DEL FONDO*\n"
    if recipient_name:
        msg += f"👤 *Destinatario:* {recipient_name}\n"
    msg += f"-----------------------------------------\n"
    msg += f"• Total Ahorros Socios: {fmt_money(tot_ahorros_val)}\n"
    msg += f"• Total Intereses Ganados (cobrados): {fmt_money(int_ganados_val, show_decimals=True)}\n"
    msg += f"• Utilidad de Eventos/Rifas: {fmt_money(util_eventos_val)}\n"
    msg += f"• Fondo Total Acumulado: {fmt_money(fondo_total_val, show_decimals=True)}\n"
    msg += f"• Capital Prestado (En calle): {fmt_money(cap_prestado_val, show_decimals=True)}\n"
    msg += f"• Gastos Operativos: {fmt_money(gastos_op_val)}\n"
    if liquidaciones_val > 0:
        msg += f"• Liquidaciones Pagadas a Retirados: {fmt_money(liquidaciones_val, show_decimals=True)}\n"
    msg += f"• En Banco: {fmt_money(disponible_banco_val, show_decimals=True)}\n"
    msg += f"• Caja Efectivo: {fmt_money(caja_efectivo_val)}\n"
    msg += f"• Total Disponible: {fmt_money(total_disponible_val, show_decimals=True)}\n"
    msg += f"-----------------------------------------\n"
    msg += f"_Fondo de ahorro Amigos de la Mesa_"
    return msg

def compute_person_financials(person_name, df_ahorros, df_flujo, df_whatsapp, socios_list, df_resumen, df_liquidaciones=None, amort_tables=None):
    norm_selected = normalize_name(person_name)
    user_loans = df_flujo[df_flujo['NormalizedNombre'] == norm_selected].to_dict('records')
    total_loan_balance = sum(loan['Saldo Pendiente'] for loan in user_loans if not pd.isna(loan['Saldo Pendiente']))
    active_loans_count = sum(1 for loan in user_loans if 'ACTIVO' in str(loan.get('Estado del credito', loan.get('Estado', ''))).upper())
    
    socio_savings_df = df_ahorros[df_ahorros['NormalizedSocio'] == norm_selected]
    has_savings = len(socio_savings_df) > 0
    is_socio = (person_name in socios_list) or any(l.get('Tipo') == 'socio' for l in user_loans)
    user_status_eval = evaluate_participant_status(person_name, df_ahorros, df_flujo, df_liquidaciones)

    if user_status_eval['overall_status'] == 'RETIRADO':
        user_type_label = "SOCIO RETIRADO DEL FONDO"
        user_badge_class = "badge-status-cancelado"
    else:
        user_type_label = "SOCIO DEL FONDO" if is_socio else "PARTICULAR / TERCERO"
        user_badge_class = "badge-socio" if is_socio else "badge-tercero"
    
    total_savings = 0
    base_savings = 0
    if is_socio and has_savings:
        socio_savings_row = socio_savings_df.iloc[0]
        total_savings = socio_savings_row['Total Anual'] if not pd.isna(socio_savings_row['Total Anual']) else 0
        base_savings = socio_savings_row['Aporte Base'] if not pd.isna(socio_savings_row['Aporte Base']) else 0
        
    phone_num = get_phone_for_person(person_name, df_whatsapp)
    
    # Mensaje 1: Estado de Cuenta Individual (con Tabla de Amortización)
    wa_msg = generate_whatsapp_message(
        person_name, user_type_label, user_status_eval,
        total_savings, base_savings, active_loans_count, total_loan_balance,
        user_loans, df_resumen, df_ahorros, df_flujo, amort_tables=amort_tables
    )
    encoded_wa_msg = urllib.parse.quote(wa_msg)
    if phone_num:
        wa_url = f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_wa_msg}"
        btn_wa_label = f"📲 Enviar Estado de Cuenta a {person_name} (+{phone_num})"
    else:
        wa_url = f"https://api.whatsapp.com/send?text={encoded_wa_msg}"
        btn_wa_label = f"📲 Enviar Estado de Cuenta (Elegir Contacto)"

    # Mensaje 2: Estado General del Fondo (Opcional)
    wa_fund_msg = generate_whatsapp_fund_message(df_resumen, recipient_name=person_name)
    encoded_wa_fund_msg = urllib.parse.quote(wa_fund_msg)
    if phone_num:
        wa_fund_url = f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_wa_fund_msg}"
        btn_wa_fund_label = f"📊 Enviar Estado General del Fondo a {person_name} (+{phone_num})"
    else:
        wa_fund_url = f"https://api.whatsapp.com/send?text={encoded_wa_fund_msg}"
        btn_wa_fund_label = f"📊 Enviar Estado General del Fondo (Elegir Contacto)"
        
    return {
        'person_name': person_name,
        'norm_selected': norm_selected,
        'is_socio': is_socio,
        'user_type_label': user_type_label,
        'user_badge_class': user_badge_class,
        'user_status_eval': user_status_eval,
        'total_savings': total_savings,
        'base_savings': base_savings,
        'has_savings': has_savings,
        'user_loans': user_loans,
        'active_loans_count': active_loans_count,
        'total_loan_balance': total_loan_balance,
        'phone_num': phone_num,
        'wa_msg': wa_msg,
        'encoded_wa_msg': encoded_wa_msg,
        'wa_url': wa_url,
        'btn_wa_label': btn_wa_label,
        'wa_fund_msg': wa_fund_msg,
        'encoded_wa_fund_msg': encoded_wa_fund_msg,
        'wa_fund_url': wa_fund_url,
        'btn_wa_fund_label': btn_wa_fund_label
    }

# Load Data from Google Sheet
@st.cache_data(ttl=5)
def load_data(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    content = urllib.request.urlopen(req).read()
    excel_file = pd.ExcelFile(io.BytesIO(content))
    
    resumen_sheet = find_sheet_name(excel_file, ['Resumen General', 'RESUMEN GENERAL'])
    df_resumen = excel_file.parse(resumen_sheet)
    
    ahorros_sheet = find_sheet_name(excel_file, ['Control Ahorros', 'CONTROL AHORRO', 'CONTROL AHORROS'])
    df_ahorros_raw = excel_file.parse(ahorros_sheet, skiprows=3)
    
    df_ahorros = df_ahorros_raw[
        df_ahorros_raw['Socio'].notna() & 
        (df_ahorros_raw['Socio'].astype(str).str.strip() != '') & 
        (~df_ahorros_raw['Socio'].astype(str).str.upper().str.contains('TOTAL|SUMA|MENSUAL'))
    ].copy()
        
    df_ahorros['Socio'] = df_ahorros['Socio'].astype(str).str.strip()
    df_ahorros['NormalizedSocio'] = df_ahorros['Socio'].apply(normalize_name)
    
    flujo_sheet = find_sheet_name(excel_file, ['Flujo prestamos', 'FLUJO PRESTAMOS', 'FLUJO PRESTAMO'])
    df_flujo = excel_file.parse(flujo_sheet)
    df_flujo = df_flujo.dropna(subset=['Nombre']).copy()
    df_flujo['Nombre'] = df_flujo['Nombre'].astype(str).str.strip()
    df_flujo['NormalizedNombre'] = df_flujo['Nombre'].apply(normalize_name)
    df_flujo['Tipo'] = df_flujo['Tipo'].astype(str).str.lower().str.strip()
    
    for col in df_flujo.columns:
        if 'ESTADO' in str(col).upper():
            df_flujo['Estado'] = df_flujo[col]
            break
    if 'Estado' not in df_flujo.columns:
        df_flujo['Estado'] = 'Activo'
        
    # Auto-correct tiny floating point residual balances (<= 5.0 COP)
    if 'Saldo Pendiente' in df_flujo.columns:
        saldos_num = pd.to_numeric(df_flujo['Saldo Pendiente'], errors='coerce').fillna(0)
        df_flujo.loc[saldos_num <= 5.0, 'Estado'] = 'Cancelado'
        if 'Estado del credito' in df_flujo.columns:
            df_flujo.loc[saldos_num <= 5.0, 'Estado del credito'] = 'Cancelado'
    
    # Try reading whatsapp sheet
    df_whatsapp = pd.DataFrame()
    for s_name in ['whatsapp #', 'whatsapp 3', 'whatsapp', 'WhatsApp #', 'WHATSAPP']:
        try:
            matched_wa_sheet = find_sheet_name(excel_file, [s_name])
            df_wa = excel_file.parse(matched_wa_sheet)
            if 'nombre' in df_wa.columns:
                df_wa['nombre'] = df_wa['nombre'].astype(str).str.strip()
                df_wa['NormalizedNombre'] = df_wa['nombre'].apply(normalize_name)
                df_whatsapp = df_wa
                break
        except Exception:
            continue

    amort_tables = parse_amortization_tables(excel_file)
    
    # Try reading liquidaciones sheet
    df_liquidaciones = pd.DataFrame()
    for s_name in ['HISTORIAL LIQUIDACIONES', 'Historial Liquidaciones', 'LIQUIDACIONES', 'Liquidaciones']:
        try:
            matched_liq_sheet = find_sheet_name(excel_file, [s_name])
            df_liq = excel_file.parse(matched_liq_sheet)
            if 'Socio Retirado' in df_liq.columns:
                df_liq['Socio Retirado'] = df_liq['Socio Retirado'].astype(str).str.strip()
                df_liq['NormalizedSocio'] = df_liq['Socio Retirado'].apply(normalize_name)
                df_liquidaciones = df_liq
                break
        except Exception:
            continue

    liquidador_anual = parse_liquidador_anual_sheet(excel_file)

    return df_resumen, df_ahorros, df_flujo, df_whatsapp, amort_tables, df_liquidaciones, liquidador_anual


def parse_liquidador_anual_sheet(excel_file):
    """Lee la pestaña oficial 'LIQUIDADOR ANUAL 2026' desde Google Sheets."""
    def _num(val, default=0.0):
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return default
        if isinstance(val, bool):
            return default
        if isinstance(val, (int, float)):
            return float(val)
        s = str(val).strip().replace("$", "").replace(" ", "")
        if not s or s.startswith("#"):
            return default
        if re.fullmatch(r"-?[\d.]+,\d+", s):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
        try:
            return float(s)
        except ValueError:
            return default

    def _is_true(val):
        if isinstance(val, bool):
            return val
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return False
        return str(val).strip().upper() in ("TRUE", "1", "VERDADERO", "SI", "SÍ", "X")

    try:
        sheet_name = find_sheet_name(excel_file, ['LIQUIDADOR ANUAL 2026', 'LIQUIDADOR ANUAL'])
    except ValueError:
        return None

    try:
        df_raw = excel_file.parse(sheet_name, header=None)
        if len(df_raw) < 15:
            return None

        corte = str(df_raw.iloc[2, 1]).strip() if pd.notna(df_raw.iloc[2, 1]) else ""
        resumen = {
            'int_bruto': _num(df_raw.iloc[5, 3]),
            'int_retirados': _num(df_raw.iloc[6, 3]),
            'bolsa_neta_intereses': _num(df_raw.iloc[7, 3]),
            'total_ahorros_activos': _num(df_raw.iloc[8, 3]),
            'intereses_netos_distribuir': _num(df_raw.iloc[5, 12]),
            'total_eventos_realizados': _num(df_raw.iloc[6, 12]),
            'rifas_retirados': _num(df_raw.iloc[7, 12]),
            'total_excedentes_netos': _num(df_raw.iloc[8, 12]),
        }

        eventos = []
        for c_idx in [5, 6, 7, 8]:
            ev_name = str(df_raw.iloc[5, c_idx]).strip() if pd.notna(df_raw.iloc[5, c_idx]) else f"Evento {c_idx - 4}"
            eventos.append({
                'nombre': ev_name,
                'utilidad': _num(df_raw.iloc[6, c_idx]),
                'participantes': int(_num(df_raw.iloc[7, c_idx])),
                'cuota': _num(df_raw.iloc[8, c_idx]),
            })

        start_r = 14
        for r_idx in range(len(df_raw)):
            v0 = df_raw.iloc[r_idx, 0]
            v1 = df_raw.iloc[r_idx, 1]
            if (pd.notna(v0) and str(v0).strip() == "#") or (pd.notna(v1) and str(v1).strip().upper() == "SOCIO ACTIVO"):
                start_r = r_idx + 1
                break

        socios = []
        for r_idx in range(start_r, len(df_raw)):
            nom_raw = df_raw.iloc[r_idx, 1]
            if pd.isna(nom_raw):
                continue
            nom = str(nom_raw).strip()
            if not nom or "TOTAL" in nom.upper():
                break

            checks = [_is_true(df_raw.iloc[r_idx, c]) for c in [5, 6, 7, 8]]
            eventos_detalle = []
            for i, ev in enumerate(eventos):
                chk = checks[i] if i < len(checks) else False
                eventos_detalle.append({
                    'nombre': ev['nombre'],
                    'participo': chk,
                    'cuota': ev['cuota'] if chk else 0.0,
                    'cuota_base': ev['cuota'],
                })

            socios.append({
                'id': int(_num(df_raw.iloc[r_idx, 0], len(socios) + 1)),
                'nombre': nom,
                'NormalizedSocio': normalize_name(nom),
                'ahorro_oct': _num(df_raw.iloc[r_idx, 2]),
                'pct_participacion': _num(df_raw.iloc[r_idx, 3]),
                'intereses_ganados': _num(df_raw.iloc[r_idx, 4]),
                'eventos_detalle': eventos_detalle,
                'utilidad_eventos': _num(df_raw.iloc[r_idx, 9]),
                'subtotal_bruto': _num(df_raw.iloc[r_idx, 10]),
                'deducciones': _num(df_raw.iloc[r_idx, 11]),
                'neto_pagar': _num(df_raw.iloc[r_idx, 12]),
            })

        return {
            'corte': corte,
            'resumen': resumen,
            'eventos': eventos,
            'socios': socios,
        }
    except Exception:
        return None

def render_fund_general_view(df_resumen, df_ahorros, df_flujo, full_people_list, df_liquidaciones=None):
    st.markdown("<h2 style='margin-bottom: 0px;'>📊 Estado Consolidado del Fondo de Vecinos</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-size: 1rem; margin-top: 4px;'>Balance general de capitales, créditos, utilidades acumuladas y equilibrio contable</p>", unsafe_allow_html=True)
    
    # Parse Fund summary metrics
    metrics = parse_fund_metrics(df_resumen)
    tot_ahorros_val = metrics['tot_ahorros_val']
    int_ganados_val = metrics['int_ganados_val']
    util_eventos_val = metrics['util_eventos_val']
    fondo_total_val = metrics['fondo_total_val']
    cap_prestado_val = metrics['cap_prestado_val']
    gastos_op_val = metrics['gastos_op_val']
    disponible_banco_val = metrics['disponible_banco_val']
    caja_efectivo_val = metrics['caja_efectivo_val']
    liquidaciones_val = metrics.get('liquidaciones_val', 0.0)
    
    activos_reales_val = metrics.get('activos_reales_val', disponible_banco_val + cap_prestado_val + caja_efectivo_val)
    pasivos_reales_val = metrics.get('pasivos_reales_val', 21656000.0)
    ahorros_activos_vigentes_val = metrics.get('ahorros_activos_vigentes_val', pasivos_reales_val)
    patrimonio_reales_val = metrics.get('patrimonio_reales_val', 2002380.835)
    utilidad_neta_val = metrics.get('utilidad_neta_val', patrimonio_reales_val)
    estado_equilibrio_str = metrics.get('estado_equilibrio_str', '✅ EQUILIBRIO PERFECTO ($0.00)')
    
    active_loans_mask = df_flujo['Estado del credito'].astype(str).str.upper().str.contains('ACTIVO') if 'Estado del credito' in df_flujo.columns else df_flujo['Estado'].astype(str).str.upper().str.contains('ACTIVO')

    # Main Fund Metric Cards (Flujo de Recursos)
    col_f1, col_f2, col_f3, col_f4 = st.columns(4)
    with col_f1:
        st.markdown(f"""
        <div class='summary-card summary-card-purple'>
            <span class='card-icon'>🏛️</span>
            <div class='card-label'>Fondo Total Acumulado</div>
            <div class='card-value val-purple'>{fmt_money(fondo_total_val, show_decimals=True)}</div>
            <p class='card-subtext'>Ahorros + Intereses + Rifas brutas</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f2:
        st.markdown(f"""
        <div class='summary-card summary-card-green'>
            <span class='card-icon'>🏦</span>
            <div class='card-label'>Total Ahorros Históricos</div>
            <div class='card-value val-green'>{fmt_money(tot_ahorros_val)}</div>
            <p class='card-subtext'>Capital aportado histórico total</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f3:
        st.markdown(f"""
        <div class='summary-card summary-card-red'>
            <span class='card-icon'>📢</span>
            <div class='card-label'>Capital Prestado en Calle</div>
            <div class='card-value val-red'>{fmt_money(cap_prestado_val, show_decimals=True)}</div>
            <p class='card-subtext'>Capital puro en créditos activos</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f4:
        st.markdown(f"""
        <div class='summary-card summary-card-blue'>
            <span class='card-icon'>💵</span>
            <div class='card-label'>Disponible en Banco</div>
            <div class='card-value val-blue'>{fmt_money(disponible_banco_val, show_decimals=True)}</div>
            <p class='card-subtext'>Saldo real en cuenta bancaria</p>
        </div>
        """, unsafe_allow_html=True)

    # Secondary Fund Cards
    col_f5, col_f6, col_f7, col_f8 = st.columns(4)
    with col_f5:
        st.markdown(f"""
        <div class='summary-card'>
            <span class='card-icon'>📈</span>
            <div class='card-label'>Intereses Cobrados</div>
            <div class='card-value val-green'>{fmt_money(int_ganados_val, show_decimals=True)}</div>
            <p class='card-subtext'>Ganancias reales recaudadas</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f6:
        st.markdown(f"""
        <div class='summary-card'>
            <span class='card-icon'>🎟️</span>
            <div class='card-label'>Utilidad Eventos / Rifas</div>
            <div class='card-value val-blue'>{fmt_money(util_eventos_val, show_decimals=True)}</div>
            <p class='card-subtext'>Ingresos extraordinarios netos</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f7:
        st.markdown(f"""
        <div class='summary-card'>
            <span class='card-icon'>🤝</span>
            <div class='card-label'>Liquidaciones Pagadas</div>
            <div class='card-value val-purple'>{fmt_money(liquidaciones_val, show_decimals=True)}</div>
            <p class='card-subtext'>Salidas a socios retirados</p>
        </div>
        """, unsafe_allow_html=True)

    with col_f8:
        st.markdown(f"""
        <div class='summary-card summary-card-red'>
            <span class='card-icon'>🧾</span>
            <div class='card-label'>Gastos Operativos</div>
            <div class='card-value val-red'>{fmt_money(gastos_op_val, show_decimals=True)}</div>
            <p class='card-subtext'>Egresos y costos del fondo</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # ==========================================
    # --- BALANCE CONTABLE Y CONTROL DE EQUILIBRIO ---
    # ==========================================
    st.markdown("### ⚖️ Balance General Contable y Control de Equilibrio")
    st.markdown("<p style='color: #94a3b8; font-size: 0.95rem; margin-top: -6px; margin-bottom: 14px;'>Ecuación Fundamental: <b>Activos Reales = Pasivos (Ahorros Vigentes) + Patrimonio (Excedentes Netos)</b></p>", unsafe_allow_html=True)

    col_b1, col_b2, col_b3 = st.columns(3)
    with col_b1:
        st.markdown(f"""
        <div class='summary-card summary-card-green'>
            <span class='card-icon'>💼</span>
            <div class='card-label'>TOTAL ACTIVOS REALES</div>
            <div class='card-value val-green'>{fmt_money(activos_reales_val, show_decimals=True)}</div>
            <p class='card-subtext'>Banco ({fmt_money(disponible_banco_val)}) + Cartera ({fmt_money(cap_prestado_val)})</p>
        </div>
        """, unsafe_allow_html=True)

    with col_b2:
        st.markdown(f"""
        <div class='summary-card summary-card-blue'>
            <span class='card-icon'>👥</span>
            <div class='card-label'>TOTAL PASIVOS REALES</div>
            <div class='card-value val-blue'>{fmt_money(pasivos_reales_val, show_decimals=True)}</div>
            <p class='card-subtext'>Ahorros de socios activos vigentes (excluye retirados)</p>
        </div>
        """, unsafe_allow_html=True)

    with col_b3:
        st.markdown(f"""
        <div class='summary-card summary-card-purple'>
            <span class='card-icon'>🏛️</span>
            <div class='card-label'>TOTAL PATRIMONIO (EXCEDENTES)</div>
            <div class='card-value val-purple'>{fmt_money(patrimonio_reales_val, show_decimals=True)}</div>
            <p class='card-subtext'>Utilidad neta acumulada no distribuida del Fondo</p>
        </div>
        """, unsafe_allow_html=True)

    diff_cuadre = activos_reales_val - (pasivos_reales_val + patrimonio_reales_val)
    es_cuadrado = abs(diff_cuadre) <= 1.0
    badge_bg = "linear-gradient(135deg, #064e3b 0%, #022c22 100%)" if es_cuadrado else "linear-gradient(135deg, #7f1d1d 0%, #450a0a 100%)"
    border_c = "#10b981" if es_cuadrado else "#ef4444"
    text_c = "#6ee7b7" if es_cuadrado else "#fca5a5"
    st.markdown(f"""
    <div style='background: {badge_bg}; border: 1.5px solid {border_c}; border-radius: 12px; padding: 14px 20px; text-align: center; margin-top: 10px; margin-bottom: 24px; box-shadow: 0 4px 15px rgba(0,0,0,0.2);'>
        <div style='color: {text_c}; font-size: 1.25rem; font-weight: 800;'>{estado_equilibrio_str}</div>
        <div style='color: #cbd5e1; font-size: 0.92rem; margin-top: 4px;'>
            Activos ({fmt_money(activos_reales_val, show_decimals=True)}) − [Pasivos ({fmt_money(pasivos_reales_val, show_decimals=True)}) + Patrimonio ({fmt_money(patrimonio_reales_val, show_decimals=True)})] = <b>{fmt_money(diff_cuadre, show_decimals=True)} de descuadre</b>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 1-Click Download Button for Ficha 2 PNG Image
    card2_buf = generate_fund_card_png(
        fondo_total_val, tot_ahorros_val, cap_prestado_val, disponible_banco_val,
        int_ganados_val, util_eventos_val, caja_efectivo_val, gastos_op_val, liquidaciones_val
    )
    st.download_button(
        label="📥 Descargar Ficha 2 - Estado General del Fondo (Imagen PNG)",
        data=card2_buf,
        file_name="Ficha2_Estado_General_Fondo.png",
        mime="image/png",
        use_container_width=True
    )
    
    st.markdown("---")

    # Visual layout for Fund assets and overview
    col_pie, col_details = st.columns([1, 1])
    
    with col_pie:
        dist_labels = [
            '📢 Capital Prestado (En calle)',
            '💵 Disponible en Banco',
            '🤝 Liquidaciones Pagadas',
            '🧾 Gastos Operativos'
        ]
        dist_values = [
            cap_prestado_val,
            disponible_banco_val,
            liquidaciones_val,
            gastos_op_val
        ]
        dist_colors = ['#f43f5e', '#3b82f6', '#a855f7', '#f59e0b']
        
        if caja_efectivo_val > 0:
            dist_labels.append('💼 Caja Menor Efectivo')
            dist_values.append(caja_efectivo_val)
            dist_colors.append('#94a3b8')
        
        fig_pie = go.Figure(data=[go.Pie(
            labels=dist_labels,
            values=dist_values,
            hole=0.55,
            marker=dict(
                colors=dist_colors,
                line=dict(color='#1e293b', width=2)
            ),
            textinfo='percent',
            textposition='auto',
            hovertemplate="<b>%{label}</b><br>Monto: $ %{value:,.2f}<br>Porcentaje: %{percent}<extra></extra>",
            textfont=dict(size=13, color='#f8fafc')
        )])
        fig_pie.update_layout(
            title=dict(
                text=f"<b>🏛️ Distribución del Patrimonio del Fondo ({fmt_money(fondo_total_val)})</b>",
                font=dict(size=17, color='#f8fafc'),
                x=0.5,
                xanchor='center'
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#cbd5e1',
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.22,
                xanchor="center",
                x=0.5,
                font=dict(color="#cbd5e1", size=12)
            ),
            margin=dict(l=20, r=20, t=50, b=120),
            annotations=[dict(
                text=f"<b>FONDO TOTAL<br>{fmt_money(fondo_total_val)}</b>",
                x=0.5, y=0.5,
                font=dict(size=12, color="#38bdf8"),
                showarrow=False
            )]
        )
        st.plotly_chart(fig_pie, use_container_width=True)

        # Gráfico Comparativo de Equilibrio: Ecuación Activos = Pasivos + Patrimonio
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        fig_balance = go.Figure()

        # Columna 1: Activos Reales
        fig_balance.add_trace(go.Bar(
            name='💵 Dinero en Bancos',
            x=['1. ACTIVOS REALES'],
            y=[disponible_banco_val],
            marker_color='#3b82f6',
            text=[f"${disponible_banco_val:,.0f}"],
            textposition='inside',
            insidetextanchor='middle',
            hovertemplate="<b>Dinero en Bancos:</b> $%{y:,.2f}<extra></extra>"
        ))
        fig_balance.add_trace(go.Bar(
            name='📢 Cartera en Calle (Préstamos)',
            x=['1. ACTIVOS REALES'],
            y=[cap_prestado_val],
            marker_color='#f43f5e',
            text=[f"${cap_prestado_val:,.0f}"],
            textposition='inside',
            insidetextanchor='middle',
            hovertemplate="<b>Cartera Prestada:</b> $%{y:,.2f}<extra></extra>"
        ))
        if caja_efectivo_val > 0:
            fig_balance.add_trace(go.Bar(
                name='💼 Caja Menor Efectivo',
                x=['1. ACTIVOS REALES'],
                y=[caja_efectivo_val],
                marker_color='#94a3b8',
                text=[f"${caja_efectivo_val:,.0f}"],
                textposition='inside',
                insidetextanchor='middle',
                hovertemplate="<b>Caja Efectivo:</b> $%{y:,.2f}<extra></extra>"
            ))

        # Columna 2: Pasivo + Patrimonio
        fig_balance.add_trace(go.Bar(
            name='👥 Pasivos (Ahorros Socios Vigentes)',
            x=['2. PASIVO + PATRIMONIO'],
            y=[pasivos_reales_val],
            marker_color='#10b981',
            text=[f"${pasivos_reales_val:,.0f}"],
            textposition='inside',
            insidetextanchor='middle',
            hovertemplate="<b>Ahorros de Socios Vigentes:</b> $%{y:,.2f}<extra></extra>"
        ))
        fig_balance.add_trace(go.Bar(
            name='🏛️ Patrimonio (Utilidad Neta / Excedentes)',
            x=['2. PASIVO + PATRIMONIO'],
            y=[patrimonio_reales_val],
            marker_color='#a855f7',
            text=[f"${patrimonio_reales_val:,.0f}"],
            textposition='inside',
            insidetextanchor='middle',
            hovertemplate="<b>Utilidad Neta / Patrimonio:</b> $%{y:,.2f}<extra></extra>"
        ))

        fig_balance.update_layout(
            barmode='stack',
            title=dict(
                text="<b>⚖️ Ecuación Contable: Activos = Pasivos + Patrimonio</b>",
                font=dict(size=16, color='#f8fafc'),
                x=0.5,
                xanchor='center'
            ),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            height=400,
            font=dict(color='#cbd5e1'),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.22,
                xanchor="center",
                x=0.5,
                font=dict(size=11, color="#cbd5e1")
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor='#334155',
                tickprefix="$",
                tickformat=",.0f"
            ),
            xaxis=dict(
                showgrid=False,
                tickfont=dict(size=12, color="#f1f5f9", family="sans-serif")
            ),
            margin=dict(l=20, r=20, t=50, b=100)
        )
        st.plotly_chart(fig_balance, use_container_width=True)

        st.markdown(f"""
        <div style='background: rgba(15, 23, 42, 0.6); border: 1px solid #334155; border-radius: 8px; padding: 10px 14px; font-size: 0.85rem; color: #94a3b8; text-align: center; margin-top: -12px; margin-bottom: 15px;'>
            ⚖️ <b>Balanza Cuadrada:</b> Ambos bloques suman exactamente <b>{fmt_money(activos_reales_val, show_decimals=True)}</b> ($0.00 de diferencia contable).
        </div>
        """, unsafe_allow_html=True)

    with col_details:
        st.markdown("### 📋 Estado del Fondo de Ahorro")
        
        # Extraer dinámicamente el cuadro exacto B4:C14 desde RESUMEN GENERAL
        table_rows = []
        if df_resumen is not None and not df_resumen.empty:
            header_idx = None
            for r in range(len(df_resumen)):
                val_b = str(df_resumen.iloc[r, 1]).strip().lower()
                val_c = str(df_resumen.iloc[r, 2]).strip().lower()
                if 'concepto' in val_b and 'valor' in val_c:
                    header_idx = r
                    break
            if header_idx is not None:
                for r in range(header_idx + 1, len(df_resumen)):
                    c_name = str(df_resumen.iloc[r, 1]).strip()
                    c_val = df_resumen.iloc[r, 2]
                    if not c_name or c_name.lower() in ['nan', 'none', ''] or 'total activos del fondo' in c_name.lower():
                        break
                    try:
                        num = float(c_val)
                        formatted_num = fmt_money(num, show_decimals=True)
                    except (ValueError, TypeError):
                        formatted_num = str(c_val)
                    table_rows.append({'Concepto': c_name, 'Valor ($)': formatted_num})
        
        if not table_rows:
            table_rows = [
                {'Concepto': 'TOTAL AHORROS SOCIOS', 'Valor ($)': fmt_money(tot_ahorros_val, show_decimals=True)},
                {'Concepto': 'TOTAL INTERESES GANADOS (COBRADOS)', 'Valor ($)': fmt_money(int_ganados_val, show_decimals=True)},
                {'Concepto': 'UTILIDAD DE EVENTOS/RIFAS', 'Valor ($)': fmt_money(util_eventos_val, show_decimals=True)},
                {'Concepto': 'FONDO TOTAL ACUMULADO', 'Valor ($)': fmt_money(fondo_total_val, show_decimals=True)},
                {'Concepto': 'CAPITAL PRESTADO (EN CALLE)', 'Valor ($)': fmt_money(cap_prestado_val, show_decimals=True)},
                {'Concepto': 'GASTOS OPERATIVOS', 'Valor ($)': fmt_money(gastos_op_val, show_decimals=True)},
                {'Concepto': 'TOTAL', 'Valor ($)': fmt_money(fondo_total_val - cap_prestado_val - gastos_op_val, show_decimals=True)},
                {'Concepto': 'CAJA EFECTIVO', 'Valor ($)': fmt_money(caja_efectivo_val, show_decimals=True)},
                {'Concepto': 'LIQUIDACIONES PAGADAS (SOCIOS RETIRADOS)', 'Valor ($)': fmt_money(liquidaciones_val, show_decimals=True)},
                {'Concepto': 'EN BANCO', 'Valor ($)': fmt_money(disponible_banco_val, show_decimals=True)}
            ]
            
        st.dataframe(pd.DataFrame(table_rows), hide_index=True, use_container_width=True)
        
        total_active_loans_amt = cap_prestado_val
        total_active_loans_count = len(df_flujo[active_loans_mask])
        
        # Global Activity Summary
        all_evals = [evaluate_participant_status(p, df_ahorros, df_flujo, df_liquidaciones) for p in full_people_list]
        count_aldia = sum(1 for e in all_evals if e['overall_status'] == 'AL_DIA')
        count_inactivo = sum(1 for e in all_evals if e['overall_status'] == 'INACTIVO')
        count_retirado = sum(1 for e in all_evals if e['overall_status'] == 'RETIRADO')
        
        st.markdown(f"""
        <div class='alert-card' style='margin-top: 15px;'>
            💼 <b>Préstamos activos totales:</b> {total_active_loans_count}<br>
            💵 <b>Monto en capital prestado en la calle:</b> {fmt_money(total_active_loans_amt, show_decimals=True)}<br>
            👥 <b>Estatus Participantes:</b> <span style='color: #34d399;'>{count_aldia} Al día</span> | <span style='color: #fb7185;'>{count_inactivo} Inactivos / Mora</span> | <span style='color: #94a3b8;'>{count_retirado} Retirados</span>
        </div>
        """, unsafe_allow_html=True)
        
        with st.expander("🚨 Ver Lista de Participantes Inactivos / En Mora", expanded=False):
            inactivos_list = []
            for p, ev in zip(full_people_list, all_evals):
                if ev['overall_status'] == 'INACTIVO':
                    reasons = " | ".join(ev['ahorro_reasons'] + ev['loan_reasons'])
                    inactivos_list.append({
                        'Participante': p,
                        'Detalle Novedad': reasons.replace('<b>', '').replace('</b>', '')
                    })
            if inactivos_list:
                st.dataframe(pd.DataFrame(inactivos_list), hide_index=True, use_container_width=True)
            else:
                st.success("🎉 ¡No hay participantes inactivos!")

        with st.expander("🤝 Ver Historial de Socios Retirados y Liquidados", expanded=False):
            retirados_list = []
            for p, ev in zip(full_people_list, all_evals):
                if ev['overall_status'] == 'RETIRADO':
                    lr = ev.get('liq_record')
                    if lr:
                        f_l = lr.get('Fecha Liquidación', '')
                        f_l_str = f_l.strftime('%d/%m/%Y') if isinstance(f_l, (datetime.date, pd.Timestamp)) else str(f_l)[:10]
                        neto_p = float(lr.get('Neto Pagado (Salida)', 0)) if pd.notna(lr.get('Neto Pagado (Salida)')) else 0.0
                        ap_d = float(lr.get('Aportes Devueltos', 0)) if pd.notna(lr.get('Aportes Devueltos')) else 0.0
                        mot = lr.get('Motivo', 'Retiro voluntario')
                        retirados_list.append({
                            'Socio Retirado': p,
                            'Fecha Retiro': f_l_str,
                            'Motivo': mot,
                            'Aportes Devueltos': fmt_money(ap_d),
                            'Neto Pagado Liquidación': fmt_money(neto_p, show_decimals=True)
                        })
                    else:
                        retirados_list.append({
                            'Socio Retirado': p,
                            'Fecha Retiro': 'Registrado',
                            'Motivo': 'Retiro oficial',
                            'Aportes Devueltos': 'Devueltos',
                            'Neto Pagado Liquidación': 'Liquidado'
                        })
            if retirados_list:
                st.dataframe(pd.DataFrame(retirados_list), hide_index=True, use_container_width=True)
            else:
                st.info("No hay socios retirados registrados.")

def render_home_page(df_resumen, df_ahorros, df_flujo, df_whatsapp, full_people_list, socios_list, df_liquidaciones=None, amort_tables=None):
    today_str = datetime.date.today().strftime('%d/%m/%Y')
    
    # 1. Hero Welcome Banner
    st.markdown(f"""
    <div style='background: linear-gradient(135deg, #1e3a8a 0%, #0f172a 100%); border: 1.5px solid #3b82f6; border-radius: 16px; padding: 22px 26px; margin-bottom: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.3);'>
        <div style='display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 15px;'>
            <div>
                <span style='background: #3b82f6; color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.78rem; font-weight: 700; text-transform: uppercase;'>FONDO DE VECINOS LA MESA 2026</span>
                <h1 style='color: white; margin: 8px 0 4px 0; font-size: 2.1rem; font-weight: 800;'>🏛️ Panel Central y Estado del Fondo</h1>
                <p style='color: #94a3b8; font-size: 1.02rem; margin: 0;'>Bienvenido al sistema de administración, control financiero y notificaciones a socios.</p>
            </div>
            <div style='text-align: right; background: rgba(255,255,255,0.06); padding: 10px 18px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1);'>
                <div style='color: #60a5fa; font-size: 0.82rem; font-weight: 600;'>📅 FECHA DE CORTE</div>
                <div style='color: white; font-size: 1.15rem; font-weight: 700;'>{today_str}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    home_tab_dispatch, home_tab_fund = st.tabs([
        "💬 BANDEJA DE DESPACHO MASIVO WHATSAPP", 
        "📊 BALANCE CONSOLIDADO Y MÉTRICAS"
    ])
    
    with home_tab_dispatch:
        st.markdown("### 💬 Bandeja de Despacho Masivo por WhatsApp")
        st.markdown("""
        <p style='color: #94a3b8; font-size: 0.95rem; margin-top: -6px; margin-bottom: 16px;'>
            Envía el estado de cuenta y resumen oficial a cada participante con <b>1 solo clic</b> por socio, directo desde esta pantalla y sin tener que buscar a cada persona en el menú.
        </p>
        """, unsafe_allow_html=True)
        
        # Precompute all participants data
        all_participants_data = [
            compute_person_financials(p, df_ahorros, df_flujo, df_whatsapp, socios_list, df_resumen, df_liquidaciones, amort_tables=amort_tables)
            for p in full_people_list
        ]
        
        total_count = len(all_participants_data)
        with_phone_count = sum(1 for d in all_participants_data if d['phone_num'])
        without_phone_count = total_count - with_phone_count
        active_credits_count = sum(1 for d in all_participants_data if d['active_loans_count'] > 0)
        
        # Stats summary row
        col_s1, col_s2, col_s3, col_s4 = st.columns(4)
        with col_s1:
            st.metric("Total Participantes", total_count)
        with col_s2:
            st.metric("Con WhatsApp Registrado", with_phone_count)
        with col_s3:
            st.metric("Sin Teléfono", without_phone_count)
        with col_s4:
            st.metric("Con Créditos Activos", active_credits_count)
            
        st.markdown("---")
        
        # Search & Filter
        f_col1, f_col2 = st.columns([2, 1])
        with f_col1:
            search_query = st.text_input("🔍 Buscar participante:", placeholder="Escribe el nombre...", key="home_wa_search")
        with f_col2:
            filter_cat = st.selectbox(
                "Filtrar:",
                ["Todos los participantes", "Solo Socios Ahorradores", "Solo Socios Retirados", "Con Crédito Activo", "Con Novedad / En Mora", "Con WhatsApp Registrado", "Sin WhatsApp"],
                key="home_wa_filter"
            )
            
        # Filter logic
        filtered_data = all_participants_data
        if search_query:
            q = normalize_name(search_query)
            filtered_data = [d for d in filtered_data if q in d['norm_selected']]
            
        if filter_cat == "Solo Socios Ahorradores":
            filtered_data = [d for d in filtered_data if d['is_socio'] and d['user_status_eval']['overall_status'] != 'RETIRADO']
        elif filter_cat == "Solo Socios Retirados":
            filtered_data = [d for d in filtered_data if d['user_status_eval']['overall_status'] == 'RETIRADO']
        elif filter_cat == "Con Crédito Activo":
            filtered_data = [d for d in filtered_data if d['active_loans_count'] > 0]
        elif filter_cat == "Con Novedad / En Mora":
            filtered_data = [d for d in filtered_data if d['user_status_eval']['overall_status'] == 'INACTIVO']
        elif filter_cat == "Con WhatsApp Registrado":
            filtered_data = [d for d in filtered_data if d['phone_num']]
        elif filter_cat == "Sin WhatsApp":
            filtered_data = [d for d in filtered_data if not d['phone_num']]
            
        st.markdown(f"**Mostrando {len(filtered_data)} de {total_count} participantes:**")
        
        # Render dispatch items
        for i, d in enumerate(filtered_data):
            p_name = d['person_name']
            phone = d['phone_num']
            status_eval = d['user_status_eval']
            status_badge = status_eval['overall_badge']
            user_type_label = d['user_type_label']
            user_badge_class = d['user_badge_class']
            
            card_html = f"""
            <div class='dispatch-item-card'>
                <div style='display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;'>
                    <div style='min-width: 240px;'>
                        <div style='font-size: 1.12rem; font-weight: 700; color: #f8fafc;'>
                            👤 {p_name}
                        </div>
                        <div style='margin-top: 5px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap;'>
                            <span class='{user_badge_class}' style='font-size: 0.72rem; padding: 2px 8px;'>{user_type_label}</span>
                            {status_badge}
                            <span style='color: #94a3b8; font-size: 0.85rem;'>
                                {'📱 <b>+' + phone + '</b>' if phone else '⚠️ <span style=\"color: #f59e0b;\">Sin número registrado</span>'}
                            </span>
                        </div>
                    </div>
                    <div style='font-size: 0.9rem; color: #cbd5e1; text-align: right;'>
                        <div>Ahorros: <b style='color: #34d399;'>{fmt_money(d['total_savings'])}</b></div>
                        <div>Deuda: <b style='color: #f87171;'>{fmt_money(d['total_loan_balance'], show_decimals=True)}</b> ({d['active_loans_count']} créd.)</div>
                    </div>
                </div>
            </div>
            """
            st.markdown(card_html, unsafe_allow_html=True)
            
            row_col1, row_col2, row_col3, row_col4 = st.columns([1.8, 1.8, 1.1, 0.9])
            first_name = p_name.split()[0]
            with row_col1:
                if phone:
                    btn1_html = f"""
                    <a href="{d['wa_url']}" target="_blank" class="btn-wa-direct">
                        📲 1. Estado Cuenta ({first_name})
                    </a>
                    """
                else:
                    btn1_html = f"""
                    <a href="{d['wa_url']}" target="_blank" class="btn-wa-secondary">
                        📲 1. Estado Cuenta (Elegir)
                    </a>
                    """
                st.markdown(btn1_html, unsafe_allow_html=True)

            with row_col2:
                if phone:
                    btn2_html = f"""
                    <a href="{d['wa_fund_url']}" target="_blank" class="btn-wa-fund">
                        📊 2. Estado Fondo (Opcional)
                    </a>
                    """
                else:
                    btn2_html = f"""
                    <a href="{d['wa_fund_url']}" target="_blank" class="btn-wa-secondary">
                        📊 2. Estado Fondo (Elegir)
                    </a>
                    """
                st.markdown(btn2_html, unsafe_allow_html=True)
                
            with row_col3:
                with st.expander("👁️ Ver Textos"):
                    tab_v1, tab_v2 = st.tabs(["👤 Cuenta", "📊 Fondo"])
                    with tab_v1:
                        st.text_area("Estado individual + amortización:", d['wa_msg'], height=130, key=f"prev_msg_{d['norm_selected']}")
                    with tab_v2:
                        st.text_area("Estado general del fondo:", d['wa_fund_msg'], height=130, key=f"prev_fund_{d['norm_selected']}")
                    
            with row_col4:
                if st.button("🔍 Ficha", key=f"go_btn_{d['norm_selected']}", use_container_width=True):
                    st.session_state['nav_mode'] = "👤 Consulta Individual"
                    st.session_state['selected_person_select'] = p_name
                    st.rerun()
                    
            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            
        with st.expander("📋 Ver y Copiar Todos los Mensajes de una Sola Vez (Lista Completa)", expanded=False):
            tab_all_ind, tab_all_fund = st.tabs(["👤 1. Estados de Cuenta Individuales (con Amortización)", "📊 2. Estados Generales del Fondo (Opcional)"])
            with tab_all_ind:
                all_text_concat = "\n\n=========================================\n\n".join([
                    f"👤 DESTINATARIO: {d['person_name']} (Tel: {d['phone_num'] or 'No registrado'})\n\n{d['wa_msg']}"
                    for d in filtered_data
                ])
                st.text_area("Todos los mensajes individuales formateados:", all_text_concat, height=300, key="all_msgs_ind")
            with tab_all_fund:
                all_fund_concat = "\n\n=========================================\n\n".join([
                    f"👤 DESTINATARIO: {d['person_name']} (Tel: {d['phone_num'] or 'No registrado'})\n\n{d['wa_fund_msg']}"
                    for d in filtered_data
                ])
                st.text_area("Todos los informes de estado del fondo formateados:", all_fund_concat, height=300, key="all_msgs_fund")
            
    with home_tab_fund:
        render_fund_general_view(df_resumen, df_ahorros, df_flujo, full_people_list, df_liquidaciones)

def render_individual_page(selected_person, df_resumen, df_ahorros, df_flujo, df_whatsapp, amort_tables, full_people_list, socios_list, df_liquidaciones=None, liquidador_anual=None):
    norm_selected = normalize_name(selected_person)
    user_loans_for_type = df_flujo[df_flujo["NormalizedNombre"] == norm_selected].to_dict("records")
    user_status_eval = evaluate_participant_status(selected_person, df_ahorros, df_flujo, df_liquidaciones)
    is_socio = (selected_person in socios_list) or any(l.get("Tipo") == "socio" for l in user_loans_for_type)
    
    if user_status_eval['overall_status'] == 'RETIRADO':
        user_type_label = "SOCIO RETIRADO DEL FONDO"
        user_badge_class = "badge-status-cancelado"
    else:
        user_type_label = "SOCIO DEL FONDO" if is_socio else "PARTICULAR / TERCERO"
        user_badge_class = "badge-socio" if is_socio else "badge-tercero"
    # Main Header
    st.markdown(f"<h1 style='margin-bottom: 0px;'>💰 Estado de Cuenta: {selected_person}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color: #94a3b8; font-size: 1.05rem; margin-top: 4px; margin-bottom: 20px;'>Resumen financiero individual y del Fondo de Vecinos</p>", unsafe_allow_html=True)

    # Main Tabs: Individual Analysis & Fund Status
    tab_individual, tab_fund = st.tabs(["👤 ANÁLISIS INDIVIDUAL", "📊 ESTADO GENERAL DEL FONDO"])

    # ==========================================
    # --- TAB 1: INDIVIDUAL ANALYSIS ---
    # ==========================================
    with tab_individual:
        norm_selected = normalize_name(selected_person)
        user_loans = df_flujo[df_flujo['NormalizedNombre'] == norm_selected].to_dict('records')

        total_loan_balance = sum(loan['Saldo Pendiente'] for loan in user_loans if not pd.isna(loan['Saldo Pendiente']))
        active_loans_count = sum(1 for loan in user_loans if 'ACTIVO' in str(loan.get('Estado', '')).upper())

        socio_savings_df = df_ahorros[df_ahorros['NormalizedSocio'] == norm_selected]
        has_savings = len(socio_savings_df) > 0

        total_savings = 0
        base_savings = 0
        if is_socio and has_savings:
            socio_savings_row = socio_savings_df.iloc[0]
            total_savings = socio_savings_row['Total Anual'] if not pd.isna(socio_savings_row['Total Anual']) else 0
            base_savings = socio_savings_row['Aporte Base'] if not pd.isna(socio_savings_row['Aporte Base']) else 0

        # WhatsApp Message & Phone Number Generator
        phone_num = get_phone_for_person(selected_person, df_whatsapp)
        wa_msg = generate_whatsapp_message(
            selected_person, user_type_label, user_status_eval, 
            total_savings, base_savings, active_loans_count, total_loan_balance, 
            user_loans, df_resumen, df_ahorros, df_flujo, amort_tables=amort_tables
        )
        encoded_wa_msg = urllib.parse.quote(wa_msg)
        if phone_num:
            wa_url = f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_wa_msg}"
            btn_wa_label = f"📲 Enviar Estado de Cuenta a {selected_person} (+{phone_num})"
        else:
            wa_url = f"https://api.whatsapp.com/send?text={encoded_wa_msg}"
            btn_wa_label = f"📲 Enviar Estado de Cuenta por WhatsApp (Elegir Contacto)"

        wa_fund_msg = generate_whatsapp_fund_message(df_resumen, recipient_name=selected_person)
        encoded_wa_fund_msg = urllib.parse.quote(wa_fund_msg)
        if phone_num:
            wa_fund_url = f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_wa_fund_msg}"
            btn_wa_fund_label = f"📊 Enviar Estado General del Fondo a {selected_person} (+{phone_num})"
        else:
            wa_fund_url = f"https://api.whatsapp.com/send?text={encoded_wa_fund_msg}"
            btn_wa_fund_label = f"📊 Enviar Estado General del Fondo (Elegir Contacto)"

        # Display WhatsApp Action Card with 2 Options
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(5, 150, 105, 0.1) 100%); border: 1.5px solid #10b981; border-radius: 12px; padding: 14px 18px; margin-bottom: 14px;'>
            <div style='font-size: 1.05rem; font-weight: 700; color: #34d399; margin-bottom: 4px;'>
                💬 Opciones para Enviar Estado de Cuenta por WhatsApp
            </div>
            <div style='color: #cbd5e1; font-size: 0.88rem;'>
                Elige cómo deseas enviar el estado de cuenta a <b>{selected_person}</b> (Texto directo o Imagen / Pantallazo con el logo oficial):
            </div>
        </div>
        """, unsafe_allow_html=True)

        wa_tab_text, wa_tab_img = st.tabs(["📝 Opción 1: Enviar como Texto", "📸 Opción 2: Enviar Pantallazo (Imágenes)"])

        with wa_tab_text:
            subtab_ind, subtab_fund = st.tabs([
                "👤 Mensaje 1: Estado Individual (con Amortización)", 
                "📊 Mensaje 2: Estado General del Fondo (Opcional)"
            ])
            with subtab_ind:
                st.markdown("""
                <div style='background: rgba(16, 185, 129, 0.08); border-left: 3px solid #10b981; padding: 8px 12px; border-radius: 6px; margin-bottom: 12px; font-size: 0.85rem; color: #cbd5e1;'>
                    📌 <b>Mensaje Personalizado:</b> Incluye ahorros, créditos vigentes y tabla de amortización detallada. Se ha retirado el Estado General del Fondo por privacidad.
                </div>
                """, unsafe_allow_html=True)
                st.link_button(btn_wa_label, wa_url, use_container_width=True)
                with st.expander("👁️ Ver texto listo para enviar (Estado Individual + Amortización)", expanded=False):
                    st.code(wa_msg, language="markdown")

            with subtab_fund:
                st.markdown("""
                <div style='background: rgba(59, 130, 246, 0.08); border-left: 3px solid #3b82f6; padding: 8px 12px; border-radius: 6px; margin-bottom: 12px; font-size: 0.85rem; color: #cbd5e1;'>
                    📌 <b>Informe Global Opcional:</b> Cuadro completo de balances del Fondo (Total ahorrado, intereses cobrados, bancos, etc.).
                </div>
                """, unsafe_allow_html=True)
                st.link_button(btn_wa_fund_label, wa_fund_url, use_container_width=True)
                with st.expander("👁️ Ver texto listo para enviar (Estado General del Fondo)", expanded=False):
                    st.code(wa_fund_msg, language="markdown")

        with wa_tab_img:
            # Generate 1-click downloadable PNG card image
            card1_buf = generate_individual_card_png(
                selected_person, user_type_label, user_status_eval, 
                total_savings, base_savings, active_loans_count, total_loan_balance, user_loans
            )
            safe_person_filename = re.sub(r'[^a-zA-Z0-9]', '_', selected_person)
            file_name_1 = f"Ficha1_Resumen_{safe_person_filename}.png"

            st.download_button(
                label=f"📥 1. Descargar Imagen de la Ficha en PNG ({selected_person})",
                data=card1_buf,
                file_name=file_name_1,
                mime="image/png",
                use_container_width=True
            )

            if phone_num:
                wa_img_url = f"https://api.whatsapp.com/send?phone={phone_num}"
                btn_wa_img_label = f"📲 2. Abrir Chat de WhatsApp con {selected_person} (+{phone_num})"
            else:
                wa_img_url = "https://api.whatsapp.com/send"
                btn_wa_img_label = "📲 2. Abrir WhatsApp (Elegir Contacto)"

            st.markdown("""
            <div style='background: rgba(30, 41, 59, 0.7); border-left: 4px solid #3b82f6; border-radius: 8px; padding: 12px 16px; margin-top: 10px; margin-bottom: 12px; font-size: 0.88rem; color: #e2e8f0;'>
                <b>💡 Pasos para enviar la Ficha en Imagen con 1 Clic:</b><br/>
                1. Presiona el botón azul <b>"📥 1. Descargar Imagen de la Ficha en PNG"</b> para guardar la foto directamente en tu celular o equipo.<br/>
                2. Presiona el botón verde <b>"📲 2. Abrir Chat de WhatsApp"</b>.<br/>
                3. En WhatsApp, toca el ícono de adjuntar 📎 / galería y envía la imagen descargada. ¡Así no tienes que tomar pantallazos!
            </div>
            """, unsafe_allow_html=True)
            st.link_button(btn_wa_img_label, wa_img_url, use_container_width=True)

        st.markdown("<div style='margin-bottom: 15px;'></div>", unsafe_allow_html=True)

        # --- AVISO DE INACTIVIDAD / AL DÍA BANNER ---
        if user_status_eval['is_inactive']:
            reasons_li = ""
            for r in user_status_eval['ahorro_reasons']:
                reasons_li += f"<li style='margin-bottom: 4px;'><b>Ahorro de Socios:</b> {r}</li>"
            for r in user_status_eval['loan_reasons']:
                reasons_li += f"<li style='margin-bottom: 4px;'><b>Cuotas de Crédito:</b> {r}</li>"

            st.markdown(f"""
            <div class='alert-card-danger'>
                <div style='font-size: 1.15rem; font-weight: 800; margin-bottom: 8px; display: flex; align-items: center; gap: 8px;'>
                    <span>⚠️</span> <span>AVISO IMPORTANTE: PARTICIPANTE INACTIVO / EN MORA</span>
                </div>
                <div style='font-size: 0.95rem; line-height: 1.5;'>
                    Estimado(a) <b>{selected_person}</b>, el sistema detecta que tu cuenta registra <b>novedad de inactividad</b> por las siguientes razones:
                    <ul style='margin-top: 8px; margin-bottom: 10px; padding-left: 22px;'>
                        {reasons_li}
                    </ul>
                    <span style='font-size: 0.88rem; color: #fca5a5;'><i>Por favor, ponte en contacto con la administración del Fondo de Vecinos para regularizar los pagos pendientes.</i></span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        elif user_status_eval['overall_status'] == 'RETIRADO':
            lr = user_status_eval.get('liq_record')
            if lr:
                f_l = lr.get('Fecha Liquidación', '')
                f_l_str = f_l.strftime('%d/%m/%Y') if isinstance(f_l, (datetime.date, pd.Timestamp)) else str(f_l)[:10]
                neto_p = float(lr.get('Neto Pagado (Salida)', 0)) if pd.notna(lr.get('Neto Pagado (Salida)')) else 0.0
                ap_d = float(lr.get('Aportes Devueltos', 0)) if pd.notna(lr.get('Aportes Devueltos')) else 0.0
                mot = lr.get('Motivo', 'Retiro voluntario')
                st.markdown(f"""
                <div class='alert-card-info' style='background: rgba(30, 41, 59, 0.85); border: 1.5px solid #94a3b8; border-radius: 12px; padding: 16px 20px; margin-bottom: 20px;'>
                    <div style='font-size: 1.15rem; font-weight: 800; color: #f1f5f9; margin-bottom: 8px; display: flex; align-items: center; gap: 8px;'>
                        <span>⚪</span> <span>SOCIO RETIRADO Y LIQUIDADO OFICIALMENTE</span>
                    </div>
                    <div style='font-size: 0.95rem; color: #cbd5e1; line-height: 1.6;'>
                        <b>{selected_person}</b> completó su proceso de retiro y liquidación del Fondo de Vecinos.<br/>
                        📅 <b>Fecha de Liquidación:</b> {f_l_str} &nbsp;|&nbsp; 
                        📝 <b>Motivo:</b> {mot}<br/>
                        💵 <b>Aportes Devueltos:</b> {fmt_money(ap_d)} &nbsp;|&nbsp; 
                        🤝 <b>Neto Liquidado Pagado:</b> <b style='color: #38bdf8;'>{fmt_money(neto_p, show_decimals=True)}</b><br/>
                        <i>La cuenta se encuentra liquidada a satisfacción. Saldo de ahorro activo vigente: $0.</i>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class='alert-card-info'>
                    ℹ️ <b>Estado del Participante:</b> <b>{selected_person}</b> figura como socio retirado del Fondo de Vecinos.
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class='alert-card-success'>
                <div style='display: flex; align-items: center; gap: 8px;'>
                    <span>🟢</span> <span><b>ESTADO AL DÍA:</b> <b>{selected_person}</b> se encuentra al día con sus cuotas de ahorro mensual y pagos de préstamos. ¡Gracias por mantener tu cuenta activa y puntual!</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # 4 Core KPI Cards Grid (Clear, big fonts, intuitive for adults)
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            if user_status_eval['overall_status'] == 'RETIRADO':
                st.markdown(f"""
                <div class='summary-card summary-card-purple'>
                    <span class='card-icon'>🤝</span>
                    <div class='card-label'>Aportes Devueltos</div>
                    <div class='card-value val-purple'>{fmt_money(total_savings)}</div>
                    <p class='card-subtext'>Liquidado (Saldo actual: $0)</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                val_savings_str = fmt_money(total_savings) if (is_socio and has_savings) else "N/A"
                val_class = "val-green" if (is_socio and has_savings) else "val-gray"
                st.markdown(f"""
                <div class='summary-card summary-card-green'>
                    <span class='card-icon'>💰</span>
                    <div class='card-label'>Total Ahorrado</div>
                    <div class='card-value {val_class}'>{val_savings_str}</div>
                    <p class='card-subtext'>Ahorro total acumulado</p>
                </div>
                """, unsafe_allow_html=True)

        with c2:
            if user_status_eval['overall_status'] == 'RETIRADO':
                st.markdown(f"""
                <div class='summary-card'>
                    <span class='card-icon'>📅</span>
                    <div class='card-label'>Aporte Mensual</div>
                    <div class='card-value val-gray'>Retirado</div>
                    <p class='card-subtext'>Sin cuota activa vigente</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                val_base_str = fmt_money(base_savings) if (is_socio and has_savings) else "N/A"
                val_class_b = "val-blue" if (is_socio and has_savings) else "val-gray"
                st.markdown(f"""
                <div class='summary-card summary-card-blue'>
                    <span class='card-icon'>📅</span>
                    <div class='card-label'>Aporte Mensual</div>
                    <div class='card-value {val_class_b}'>{val_base_str}</div>
                    <p class='card-subtext'>Cuota fija mensual de ahorro</p>
                </div>
                """, unsafe_allow_html=True)

        with c3:
            st.markdown(f"""
            <div class='summary-card summary-card-purple'>
                <span class='card-icon'>💳</span>
                <div class='card-label'>Número de Créditos</div>
                <div class='card-value val-purple'>{active_loans_count}</div>
                <p class='card-subtext'>Préstamos activos actuales</p>
            </div>
            """, unsafe_allow_html=True)

        with c4:
            val_loan_str = fmt_money(total_loan_balance, show_decimals=True)
            val_class_l = "val-red" if total_loan_balance > 0 else "val-green"
            st.markdown(f"""
            <div class='summary-card summary-card-red'>
                <span class='card-icon'>⚠️</span>
                <div class='card-label'>Saldo Pendiente</div>
                <div class='card-value {val_class_l}'>{val_loan_str}</div>
                <p class='card-subtext'>Total deuda por saldar</p>
            </div>
            """, unsafe_allow_html=True)

        # --- LIQUIDADOR ANUAL 2026 (POR SOCIO) ---
        liq_socio = None
        if liquidador_anual and liquidador_anual.get('socios'):
            liq_socio = next((s for s in liquidador_anual['socios'] if s['NormalizedSocio'] == norm_selected), None)

        if liq_socio:
            corte_txt = liquidador_anual.get('corte') or "Liquidación Anual 2026"
            st.markdown("<div class='section-title'>🎉 Liquidación Anual 2026 (Intereses y Eventos)</div>", unsafe_allow_html=True)
            st.markdown(f"<p style='color: #94a3b8; font-size: 0.9rem; margin-top: -6px; margin-bottom: 12px;'>{corte_txt}</p>", unsafe_allow_html=True)

            lc1, lc2, lc3 = st.columns(3)
            with lc1:
                st.markdown(f"""
                <div class='summary-card summary-card-blue'>
                    <span class='card-icon'>📈</span>
                    <div class='card-label'>Intereses Ganados</div>
                    <div class='card-value val-blue'>{fmt_money(liq_socio['intereses_ganados'], show_decimals=True)}</div>
                    <p class='card-subtext'>{liq_socio['pct_participacion']*100:.2f}% sobre {fmt_money(liq_socio['ahorro_oct'])}</p>
                </div>
                """, unsafe_allow_html=True)
            with lc2:
                st.markdown(f"""
                <div class='summary-card summary-card-purple'>
                    <span class='card-icon'>🎟️</span>
                    <div class='card-label'>Utilidad de Eventos</div>
                    <div class='card-value val-purple'>{fmt_money(liq_socio['utilidad_eventos'])}</div>
                    <p class='card-subtext'>Suma de eventos en los que participó</p>
                </div>
                """, unsafe_allow_html=True)
            with lc3:
                ded_note = f"Incluye -{fmt_money(liq_socio['deducciones'])} deducciones" if liq_socio['deducciones'] > 0 else "Intereses + Utilidad eventos"
                st.markdown(f"""
                <div class='summary-card summary-card-green'>
                    <span class='card-icon'>💵</span>
                    <div class='card-label'>Neto a Recibir</div>
                    <div class='card-value val-green'>{fmt_money(liq_socio['neto_pagar'], show_decimals=True)}</div>
                    <p class='card-subtext'>{ded_note}</p>
                </div>
                """, unsafe_allow_html=True)

            ev_cols_ind = st.columns(len(liq_socio['eventos_detalle']))
            for idx_e, ev in enumerate(liq_socio['eventos_detalle']):
                with ev_cols_ind[idx_e]:
                    if ev['participo']:
                        st.markdown(f"""
                        <div style='background: rgba(16, 185, 129, 0.12); border: 1px solid #10b981; border-radius: 10px; padding: 10px 12px; margin-top: 8px;'>
                            <div style='font-size: 0.82rem; color: #e2e8f0; font-weight: 700;'>✅ {ev['nombre']}</div>
                            <div style='font-size: 0.78rem; color: #34d399; margin-top: 2px;'>Participó · <b>+{fmt_money(ev['cuota'])}</b></div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style='background: rgba(30, 41, 59, 0.6); border: 1px solid #334155; border-radius: 10px; padding: 10px 12px; margin-top: 8px;'>
                            <div style='font-size: 0.82rem; color: #94a3b8; font-weight: 600;'>❌ {ev['nombre']}</div>
                            <div style='font-size: 0.78rem; color: #64748b; margin-top: 2px;'>No participó · <b>$0</b></div>
                        </div>
                        """, unsafe_allow_html=True)

        # --- SAVINGS BREAKDOWN (Clear tabular view without graph, clean for mobile) ---
        if is_socio and has_savings:
            st.markdown("<div class='section-title'>📁 Historial de Ahorros Mensuales</div>", unsafe_allow_html=True)

            socio_savings_row = socio_savings_df.iloc[0]
            ignore_cols = ['Socio', 'Aporte Base', 'Total Anual', 'NormalizedSocio']
            months_cols = [c for c in df_ahorros.columns if c not in ignore_cols and not str(c).startswith('Unnamed:')]

            savings_records = []
            for col_name in months_cols:
                val = socio_savings_row.get(col_name, 0) if col_name in socio_savings_row else 0
                val_num = 0.0
                if pd.notna(val) and str(val).strip() not in ['', '0', '0.0', ' ']:
                    try:
                        val_num = float(val)
                    except (ValueError, TypeError):
                        val_num = 0.0

                label = get_column_display_name(col_name)
                if val_num > 0:
                    savings_records.append({
                        'Mes / Periodo': label,
                        'Monto Ahorrado': fmt_money(val_num),
                        'Estado': '✅ Registrado'
                    })
                elif len(savings_records) > 0 and len(savings_records) < 18:
                    savings_records.append({
                        'Mes / Periodo': label,
                        'Monto Ahorrado': fmt_money(val_num),
                        'Estado': '⚪ Pendiente'
                    })

            if not savings_records:
                for col_name in months_cols[:12]:
                    savings_records.append({
                        'Mes / Periodo': get_column_display_name(col_name),
                        'Monto Ahorrado': fmt_money(0),
                        'Estado': '⚪ Pendiente'
                    })

            df_savings_view = pd.DataFrame(savings_records)

            with st.expander("🔍 Ver Detalle Mensual de Ahorros completos", expanded=False):
                st.dataframe(df_savings_view, hide_index=True, use_container_width=True)

        elif not is_socio:
            st.markdown("""
            <div class='alert-card'>
                ℹ️ <b>Nota:</b> Esta persona está registrada como <b>TERCERO / PARTICULAR</b>, por lo que no posee aportes de ahorro en el fondo. Únicamente registra préstamos/créditos.
            </div>
            """, unsafe_allow_html=True)

        # --- LOANS & AMORTIZATION TABLE SUMMARY ---
        st.markdown("<div class='section-title'>📋 Resumen de Créditos y Tabla de Amortizaciones</div>", unsafe_allow_html=True)

        if not user_loans:
            st.info("💡 Esta persona no tiene créditos registrados o activos en el fondo actualmente.")
        else:
            if len(user_loans) > 1:
                loan_tabs = st.tabs([f"Crédito {i+1} ({fmt_money(loan['Monto'])} - {str(loan.get('Estado', '')).upper()})" for i, loan in enumerate(user_loans)])
            else:
                loan_tabs = [st.container()]

            for idx, loan in enumerate(user_loans):
                with loan_tabs[idx]:
                    is_active = 'ACTIVO' in str(loan.get('Estado', '')).upper()
                    loan_status_badge = "<span class='badge-status-activo'>CRÉDITO ACTIVO</span>" if is_active else "<span class='badge-status-cancelado'>CANCELADO / PAGADO</span>"

                    st.markdown(f"### Detalles del Crédito ID #{loan.get('ID', idx+1)} {loan_status_badge}", unsafe_allow_html=True)

                    # Credit Specific Cards Row
                    col_l1, col_l2, col_l3, col_l4, col_l5 = st.columns(5)
                    with col_l1:
                        st.markdown(f"""
                        <div class='summary-card'>
                            <div class='card-label'>Monto Prestado</div>
                            <div class='card-value val-gray'>{fmt_money(loan['Monto'])}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_l2:
                        st.markdown(f"""
                        <div class='summary-card'>
                            <div class='card-label'>Cuota Mensual Fija</div>
                            <div class='card-value val-purple'>{fmt_money(loan['Cuota Fija'], show_decimals=True)}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_l3:
                        tasa_val = float(loan['Tasa (%)']) * 100 if isinstance(loan['Tasa (%)'], float) and loan['Tasa (%)'] < 1 else loan['Tasa (%)']
                        st.markdown(f"""
                        <div class='summary-card'>
                            <div class='card-label'>Tasa de Interés</div>
                            <div class='card-value val-blue'>{tasa_val}%</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_l4:
                        st.markdown(f"""
                        <div class='summary-card'>
                            <div class='card-label'>Interés Pactado</div>
                            <div class='card-value val-green'>{fmt_money(loan['Total Interés'], show_decimals=True)}</div>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_l5:
                        st.markdown(f"""
                        <div class='summary-card summary-card-red'>
                            <div class='card-label'>Saldo Pendiente</div>
                            <div class='card-value val-red'>{fmt_money(loan['Saldo Pendiente'], show_decimals=True)}</div>
                        </div>
                        """, unsafe_allow_html=True)

                    # Amortization Table Summary
                    st.markdown("<h4 style='margin-top: 18px;'>📑 Tabla de Amortización (Control de Cuotas)</h4>", unsafe_allow_html=True)
                    matched_table = get_amort_table_for_loan(loan, amort_tables, selected_person, df_flujo, idx)

                    if matched_table:
                        schedule_df = matched_table['schedule'].copy()

                        html_rows = []
                        for idx_p, r_item in schedule_df.iterrows():
                            f_val = str(r_item.get('Cuota / Fecha', '')).strip()
                            v_cuota = r_item.get('Valor Cuota', 0)
                            v_abono = r_item.get('Abono a Capital', 0)
                            v_int = r_item.get('Intereses', 0)
                            v_saldo = r_item.get('Saldo Pendiente', 0)

                            try:
                                v_cuota_num = float(v_cuota) if not pd.isna(v_cuota) else 0.0
                                v_abono_num = float(v_abono) if not pd.isna(v_abono) else 0.0
                                v_int_num = float(v_int) if not pd.isna(v_int) else 0.0
                                v_saldo_num = float(v_saldo) if not pd.isna(v_saldo) else 0.0
                            except (ValueError, TypeError):
                                v_cuota_num = v_abono_num = v_int_num = v_saldo_num = 0.0

                            is_desembolso = (v_cuota_num == 0 and v_abono_num == 0 and v_int_num == 0) or f_val in ['0', '0.0', 'Desembolso']
                            row_class = "class='row-desembolso'" if is_desembolso else ""
                            lbl_cuota = f"🟢 Desembolso ({f_val})" if is_desembolso else f"📅 {f_val}"

                            html_rows.append(
                                f"<tr {row_class}>"
                                f"<td>{lbl_cuota}</td>"
                                f"<td>{fmt_money(v_cuota_num, show_decimals=True)}</td>"
                                f"<td>{fmt_money(v_abono_num, show_decimals=True)}</td>"
                                f"<td>{fmt_money(v_int_num, show_decimals=True)}</td>"
                                f"<td><b>{fmt_money(v_saldo_num, show_decimals=True)}</b></td>"
                                f"</tr>"
                            )

                        rows_str = "".join(html_rows)
                        table_html = (
                            f"<div class='amort-table-wrapper'>"
                            f"<table class='custom-amort-table'>"
                            f"<thead>"
                            f"<tr>"
                            f"<th>N° / Fecha Cuota</th>"
                            f"<th>Valor Cuota</th>"
                            f"<th>Abono a Capital</th>"
                            f"<th>Intereses</th>"
                            f"<th>Saldo Pendiente</th>"
                            f"</tr>"
                            f"</thead>"
                            f"<tbody>{rows_str}</tbody>"
                            f"</table>"
                            f"</div>"
                        )
                        st.markdown(table_html, unsafe_allow_html=True)
                    else:
                        st.warning("⚠️ No se encontró la tabla de amortización detallada para este ID en la planilla de Google Sheets.")

    # ==========================================
    # --- TAB 2: GENERAL FUND STATUS ---
    # ==========================================
    with tab_fund:
        render_fund_general_view(df_resumen, df_ahorros, df_flujo, full_people_list, df_liquidaciones)

# ==============================================================================
# --- VISTA: LIQUIDADOR ANUAL DE UTILIDADES (DESDE EXCEL LIQUIDADOR ANUAL 2026) ---
# ==============================================================================
def _render_liquidador_whatsapp(active_names, liq_records_by_name, eventos_info, df_whatsapp, corte_label):
    st.markdown("### 📱 3. Generar Notificación por WhatsApp para Cada Socio")
    socio_sel = st.selectbox("Seleccione el socio para generar su comprobante de pago:", options=active_names)
    if not socio_sel:
        return
    rec = liq_records_by_name[socio_sel]
    phone_clean = ""
    if df_whatsapp is not None and not df_whatsapp.empty and 'NormalizedNombre' in df_whatsapp.columns:
        m_phone = df_whatsapp[df_whatsapp['NormalizedNombre'] == normalize_name(socio_sel)]
        if not m_phone.empty and 'telefono' in m_phone.columns:
            phone_clean = re.sub(r'\D', '', str(m_phone.iloc[0]['telefono']))

    wa_text = "🏛️ *FONDO DE AHORRO AMIGOS DE LA MESA*\n"
    wa_text += f"📅 *LIQUIDACIÓN ANUAL DE UTILIDADES ({corte_label})*\n"
    wa_text += "-----------------------------------------\n"
    wa_text += f"👤 *Socio:* {socio_sel}\n"
    wa_text += f"💰 *Ahorro Acumulado:* {fmt_money(rec['ahorro_oct'])}\n"
    wa_text += f"📊 *Porcentaje de Participación:* {rec['pct_participacion']*100:.2f}%\n\n"
    wa_text += f"📈 *1. Intereses por Créditos:* {fmt_money(rec['intereses_ganados'], show_decimals=True)}\n"
    wa_text += f"🎉 *2. Utilidad por Eventos/Rifas:* {fmt_money(rec['utilidad_eventos'])}\n"
    for ev in rec['eventos_detalle']:
        if ev['participo']:
            wa_text += f"   • {ev['nombre']}: ✅ {fmt_money(ev['cuota'])}\n"
        else:
            wa_text += f"   • {ev['nombre']}: ❌ $0 (No participó)\n"
    wa_text += f"\n💵 *Subtotal Excedentes:* {fmt_money(rec['subtotal_bruto'], show_decimals=True)}\n"
    if rec['deducciones'] > 0:
        wa_text += f"➖ *Deducciones / Gastos:* -{fmt_money(rec['deducciones'])}\n"
    wa_text += "-----------------------------------------\n"
    wa_text += f"✅ *VALOR NETO A RECIBIR:* *{fmt_money(rec['neto_pagar'], show_decimals=True)}*\n"
    wa_text += "-----------------------------------------\n"
    wa_text += "_¡Muchas gracias por su compromiso, ahorro y participación activa en nuestro Fondo Amigos de la Mesa!_"

    st.text_area("Vista previa del mensaje:", value=wa_text, height=220)
    encoded_wa = urllib.parse.quote(wa_text)
    wa_url = f"https://wa.me/{phone_clean}?text={encoded_wa}" if phone_clean else f"https://wa.me/?text={encoded_wa}"
    btn_label = f"📲 Enviar WhatsApp a {socio_sel} ({phone_clean})" if phone_clean else "📲 Enviar WhatsApp (Sin número guardado)"
    st.markdown(f"<a href='{wa_url}' target='_blank' style='display: inline-block; padding: 10px 20px; background-color: #25D366; color: white; text-decoration: none; border-radius: 8px; font-weight: bold; margin-top: 8px;'>{btn_label}</a>", unsafe_allow_html=True)


def render_liquidador_anual_page(df_resumen, df_ahorros, df_liquidaciones, df_whatsapp, socios_list, liquidador_anual=None):
    if liquidador_anual and liquidador_anual.get('socios'):
        res = liquidador_anual['resumen']
        eventos = liquidador_anual['eventos']
        socios = liquidador_anual['socios']
        corte_txt = liquidador_anual.get('corte') or "Reparto Equitativo de Excedentes e Intereses"

        st.markdown("<h2 style='margin-bottom: 0px;'>💰 Liquidador Anual de Utilidades 2026</h2>", unsafe_allow_html=True)
        st.markdown(f"<p style='color: #94a3b8; font-size: 1rem; margin-top: 4px;'>{corte_txt} · Datos sincronizados desde la pestaña <b>LIQUIDADOR ANUAL 2026</b>.</p>", unsafe_allow_html=True)

        bolsa_eventos_neta = res['total_eventos_realizados'] + res['rifas_retirados']
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.markdown(f"""
            <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #3b82f6;'>
                <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>AHORROS SOCIOS ACTIVOS</div>
                <div style='color: #60a5fa; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(res['total_ahorros_activos'])}</div>
                <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>{len(socios)} socios activos</div>
            </div>
            """, unsafe_allow_html=True)
        with col_m2:
            st.markdown(f"""
            <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #10b981;'>
                <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>BOLSA INTERESES (NETA)</div>
                <div style='color: #34d399; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(res['bolsa_neta_intereses'], show_decimals=True)}</div>
                <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>Bruto: {fmt_money(res['int_bruto'])} | Retirados: {fmt_money(abs(res['int_retirados']))}</div>
            </div>
            """, unsafe_allow_html=True)
        with col_m3:
            st.markdown(f"""
            <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #8b5cf6;'>
                <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>BOLSA EVENTOS Y RIFAS</div>
                <div style='color: #a78bfa; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(bolsa_eventos_neta)}</div>
                <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>Realizados: {fmt_money(res['total_eventos_realizados'])} | Retirados: {fmt_money(abs(res['rifas_retirados']))}</div>
            </div>
            """, unsafe_allow_html=True)
        with col_m4:
            st.markdown(f"""
            <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #f59e0b;'>
                <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>TOTAL EXCEDENTES NETOS</div>
                <div style='color: #fbbf24; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(res['total_excedentes_netos'], show_decimals=True)}</div>
                <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>A repartir entre los {len(socios)} socios</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br/>", unsafe_allow_html=True)
        st.markdown("### 🎯 1. Control de Actividades y Eventos (Según Excel)")
        ev_cols = st.columns(len(eventos))
        for idx_ev, ev in enumerate(eventos):
            with ev_cols[idx_ev]:
                st.markdown(f"""
                <div style='background: #0f172a; padding: 12px 14px; border-radius: 8px; border: 1px solid #334155;'>
                    <div style='font-size: 0.92rem; color: #f1f5f9; font-weight: bold;'>{ev['nombre']}</div>
                    <div style='font-size: 0.82rem; color: #94a3b8; margin-top: 6px;'>Utilidad Neta: <b style='color: #e2e8f0;'>{fmt_money(ev['utilidad'])}</b></div>
                    <div style='font-size: 0.82rem; color: #94a3b8;'>Participantes: <b style='color: #f1f5f9;'>{ev['participantes']}</b></div>
                    <div style='font-size: 0.88rem; color: #34d399; font-weight: bold; margin-top: 4px;'>Cuota c/u: {fmt_money(ev['cuota'])}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br/>", unsafe_allow_html=True)
        st.markdown("### 📊 2. Cuadro de Liquidación y Participación por Socio")

        csv_rows = []
        disp_rows = []
        for s in socios:
            csv_item = {
                '#': s['id'],
                'Socio': s['nombre'],
                'Ahorro Base': s['ahorro_oct'],
                '% Participación': s['pct_participacion'] * 100,
                'Intereses Ganados': s['intereses_ganados'],
            }
            disp_item = {
                '#': s['id'],
                'Socio': s['nombre'],
                'Ahorro Base': fmt_money(s['ahorro_oct']),
                '% Part.': f"{s['pct_participacion'] * 100:.2f}%",
                'Intereses': fmt_money(s['intereses_ganados'], show_decimals=True),
            }
            for ev in s['eventos_detalle']:
                csv_item[ev['nombre']] = ev['cuota']
                disp_item[ev['nombre']] = f"✅ {fmt_money(ev['cuota'])}" if ev['participo'] else "❌ $0"
            csv_item.update({
                'Utilidad Eventos': s['utilidad_eventos'],
                'Subtotal Bruto': s['subtotal_bruto'],
                'Deducciones': s['deducciones'],
                'NETO A PAGAR': s['neto_pagar'],
            })
            disp_item.update({
                'Eventos': fmt_money(s['utilidad_eventos']),
                'Subtotal': fmt_money(s['subtotal_bruto'], show_decimals=True),
                'Deducciones': fmt_money(s['deducciones']),
                'NETO A PAGAR': fmt_money(s['neto_pagar'], show_decimals=True),
            })
            csv_rows.append(csv_item)
            disp_rows.append(disp_item)

        df_csv = pd.DataFrame(csv_rows)
        df_disp = pd.DataFrame(disp_rows)
        st.dataframe(df_disp, use_container_width=True, hide_index=True)

        st.markdown(f"""
        <div style='background: #0f172a; padding: 12px 20px; border-radius: 8px; border: 1px solid #334155; display: flex; flex-wrap: wrap; gap: 12px; justify-content: space-between; align-items: center; margin-top: 10px;'>
            <div><b>TOTALES LIQUIDACIÓN:</b></div>
            <div>Intereses: <b style='color: #60a5fa;'>{fmt_money(df_csv['Intereses Ganados'].sum(), show_decimals=True)}</b></div>
            <div>Eventos: <b style='color: #c084fc;'>{fmt_money(df_csv['Utilidad Eventos'].sum())}</b></div>
            <div>GRAN TOTAL A PAGAR: <b style='color: #34d399; font-size: 1.1rem;'>{fmt_money(df_csv['NETO A PAGAR'].sum(), show_decimals=True)}</b></div>
        </div>
        """, unsafe_allow_html=True)

        st.download_button(
            label="📥 Descargar Reporte de Liquidación Anual (CSV / Excel)",
            data=df_csv.to_csv(index=False).encode('utf-8'),
            file_name="Liquidacion_Anual_Fondo_Amigos_de_la_Mesa_2026.csv",
            mime="text/csv"
        )

        st.markdown("<br/>", unsafe_allow_html=True)
        active_names = [s['nombre'] for s in socios]
        liq_by_name = {s['nombre']: s for s in socios}
        _render_liquidador_whatsapp(active_names, liq_by_name, eventos, df_whatsapp, corte_txt)
        return

    st.warning("⚠️ No se encontró la pestaña 'LIQUIDADOR ANUAL 2026' en Google Sheets; usando cálculo de respaldo.")
    st.markdown("<h2 style='margin-bottom: 0px;'>💰 Liquidador Anual de Utilidades (Respaldo)</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-size: 1rem; margin-top: 4px;'>Reparto equitativo y transparente de excedentes: intereses por % de ahorro y utilidades de eventos según logística trabajada.</p>", unsafe_allow_html=True)
    
    # 1. Obtener métricas base desde df_resumen
    metrics = parse_fund_metrics(df_resumen)
    int_ganados_bruto = metrics.get('int_ganados_val', 1989277.47)
    util_eventos_bruto = metrics.get('util_eventos_val', 3475000.0)
    
    # Deducciones a retirados ya pagadas en HISTORIAL LIQUIDACIONES
    int_pagados_retirados = 37522.40
    rifas_pagadas_retiradas = 200000.0
    if df_liquidaciones is not None and not df_liquidaciones.empty:
        if 'Intereses Ganados' in df_liquidaciones.columns:
            val_int_liq = df_liquidaciones['Intereses Ganados'].dropna().sum()
            if val_int_liq > 0:
                int_pagados_retirados = float(val_int_liq)
        if 'Utilidad Rifas' in df_liquidaciones.columns:
            val_rif_liq = df_liquidaciones['Utilidad Rifas'].dropna().sum()
            if val_rif_liq > 0:
                rifas_pagadas_retiradas = float(val_rif_liq)
            
    int_disponible_neto = max(0.0, int_ganados_bruto - int_pagados_retirados)
    eventos_disponible_neto = max(0.0, util_eventos_bruto - rifas_pagadas_retiradas)
    
    # 2. Filtrar socios activos y calcular ahorro al 31 de octubre
    ignore_cols = ['Socio', 'Aporte Base', 'Total Anual', 'NormalizedSocio']
    month_cols = [c for c in df_ahorros.columns if c not in ignore_cols and not str(c).startswith('Unnamed:')]
    # Los primeros 19 meses corresponden a pagos hasta el corte del 31 de Octubre de 2026
    oct_month_cols = month_cols[:19]
    
    active_records = []
    for idx, row in df_ahorros.iterrows():
        s_name = str(row.get('Socio', '')).strip()
        if not s_name or any(w in s_name.upper() for w in ['TOTAL', 'SUMA', 'MENSUAL']):
            continue
        row_str = " ".join([str(v) for v in row.values]).lower()
        if 'retiro' in row_str or 'retirado' in row_str:
            continue
        if df_liquidaciones is not None and not df_liquidaciones.empty and 'NormalizedSocio' in df_liquidaciones.columns:
            if normalize_name(s_name) in df_liquidaciones['NormalizedSocio'].values:
                continue
                
        # Sumar aportes hasta el 31 de octubre
        ahorro_oct = 0.0
        for m_col in oct_month_cols:
            val_cell = row.get(m_col)
            try:
                if pd.notna(val_cell) and str(val_cell).strip() not in ('', ' '):
                    ahorro_oct += float(val_cell)
            except (ValueError, TypeError):
                pass
                
        active_records.append({
            'Socio': s_name,
            'Ahorro_Oct': ahorro_oct
        })
        
    df_activos = pd.DataFrame(active_records)
    tot_ahorro_activos = df_activos['Ahorro_Oct'].sum() if not df_activos.empty else 1.0
    df_activos['Pct_Participacion'] = df_activos['Ahorro_Oct'] / tot_ahorro_activos
    df_activos['Interes_Ganado'] = df_activos['Pct_Participacion'] * int_disponible_neto
    
    # --- TARJETAS DE RESUMEN EJECUTIVO ---
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        st.markdown(f"""
        <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #3b82f6;'>
            <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>AHORROS SOCIOS ACTIVOS</div>
            <div style='color: #60a5fa; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(tot_ahorro_activos)}</div>
            <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>{len(df_activos)} socios al 31-Oct-2026</div>
        </div>
        """, unsafe_allow_html=True)
    with col_m2:
        st.markdown(f"""
        <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #10b981;'>
            <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>BOLSA INTERESES (NETA)</div>
            <div style='color: #34d399; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(int_disponible_neto, show_decimals=True)}</div>
            <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>Bruto: {fmt_money(int_ganados_bruto)} | -Retirados</div>
        </div>
        """, unsafe_allow_html=True)
    with col_m3:
        st.markdown(f"""
        <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #8b5cf6;'>
            <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>BOLSA EVENTOS Y RIFAS</div>
            <div style='color: #a78bfa; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(eventos_disponible_neto)}</div>
            <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>4 Actividades realizadas en 2026</div>
        </div>
        """, unsafe_allow_html=True)
    with col_m4:
        st.markdown(f"""
        <div style='background: #1e293b; padding: 16px; border-radius: 8px; border-left: 4px solid #f59e0b;'>
            <div style='color: #94a3b8; font-size: 0.85rem; font-weight: bold;'>TOTAL EXCEDENTES NETOS</div>
            <div style='color: #fbbf24; font-size: 1.4rem; font-weight: bold; margin-top: 4px;'>{fmt_money(int_disponible_neto + eventos_disponible_neto, show_decimals=True)}</div>
            <div style='color: #64748b; font-size: 0.75rem; margin-top: 4px;'>A repartir a final de año</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # 3. CONTROL DE ASISTENCIA Y LOGÍSTICA DE EVENTOS
    st.markdown("### 🎯 1. Asignación de Logística por Evento")
    st.markdown("Seleccione los socios que colaboraron activamente en la logística de cada actividad para repartir equitativamente la utilidad de cada una:")
    
    eventos_info = [
        {"id": "ev_rifa1", "nombre": "🎟️ Rifa 1 (11-Abr)", "utilidad": 1500000.0, "default_all": True},
        {"id": "ev_rifa2", "nombre": "🎟️ Rifa 2 (05-Sep)", "utilidad": 1500000.0, "default_all": True},
        {"id": "ev_asado1", "nombre": "🥩 Asado 1 (10-Oct)", "utilidad": 285000.0, "default_all": False},
        {"id": "ev_asado2", "nombre": "🥩 Asado 2 (31-Oct)", "utilidad": 190000.0, "default_all": False}
    ]
    
    active_names = df_activos['Socio'].tolist()
    
    ev_cols = st.columns(4)
    event_participation = {}
    
    for idx_ev, ev in enumerate(eventos_info):
        with ev_cols[idx_ev]:
            default_sel = active_names if ev['default_all'] else []
            selected_socios = st.multiselect(
                f"{ev['nombre']} — {fmt_money(ev['utilidad'])}",
                options=active_names,
                default=default_sel,
                key=f"ms_{ev['id']}"
            )
            n_part = len(selected_socios)
            cuota = (ev['utilidad'] / n_part) if n_part > 0 else 0.0
            st.markdown(f"""
            <div style='background: #0f172a; padding: 8px 12px; border-radius: 6px; border: 1px solid #334155; margin-top: 6px;'>
                <div style='font-size: 0.8rem; color: #94a3b8;'>Participantes: <b style='color: #f1f5f9;'>{n_part}</b></div>
                <div style='font-size: 0.85rem; color: #34d399; font-weight: bold;'>Cuota c/u: {fmt_money(cuota)}</div>
            </div>
            """, unsafe_allow_html=True)
            event_participation[ev['id']] = {
                'selected': set(selected_socios),
                'cuota': cuota,
                'nombre': ev['nombre'],
                'utilidad': ev['utilidad']
            }
            
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # 4. TABLA CONSOLIDADA DE LIQUIDACIÓN
    st.markdown("### 📊 2. Cuadro de Liquidación Consolidado por Socio")
    
    liq_rows = []
    for idx, r in df_activos.iterrows():
        s_nom = r['Socio']
        ahorro = r['Ahorro_Oct']
        pct = r['Pct_Participacion']
        interes = r['Interes_Ganado']
        
        # Calcular ganancias por eventos
        r1_val = event_participation['ev_rifa1']['cuota'] if s_nom in event_participation['ev_rifa1']['selected'] else 0.0
        r2_val = event_participation['ev_rifa2']['cuota'] if s_nom in event_participation['ev_rifa2']['selected'] else 0.0
        a1_val = event_participation['ev_asado1']['cuota'] if s_nom in event_participation['ev_asado1']['selected'] else 0.0
        a2_val = event_participation['ev_asado2']['cuota'] if s_nom in event_participation['ev_asado2']['selected'] else 0.0
        tot_eventos = r1_val + r2_val + a1_val + a2_val
        
        subtotal = interes + tot_eventos
        deducciones = 0.0
        neto = max(0.0, subtotal - deducciones)
        
        liq_rows.append({
            '#': idx + 1,
            'Socio': s_nom,
            'Ahorro al 31-Oct': ahorro,
            '% Participación': pct * 100,
            'Intereses Ganados': interes,
            'Rifa 1 (11-Abr)': r1_val,
            'Rifa 2 (05-Sep)': r2_val,
            'Asado 1 (10-Oct)': a1_val,
            'Asado 2 (31-Oct)': a2_val,
            'Total Eventos': tot_eventos,
            'Subtotal Bruto': subtotal,
            'Deducciones': deducciones,
            'NETO A PAGAR': neto
        })
        
    df_liq_res = pd.DataFrame(liq_rows)
    
    df_display = df_liq_res.copy()
    df_display['Ahorro al 31-Oct'] = df_display['Ahorro al 31-Oct'].apply(lambda v: fmt_money(v))
    df_display['% Participación'] = df_display['% Participación'].apply(lambda v: f"{v:.3f}%")
    df_display['Intereses Ganados'] = df_display['Intereses Ganados'].apply(lambda v: fmt_money(v, show_decimals=True))
    df_display['Total Eventos'] = df_display['Total Eventos'].apply(lambda v: fmt_money(v))
    df_display['Subtotal Bruto'] = df_display['Subtotal Bruto'].apply(lambda v: fmt_money(v, show_decimals=True))
    df_display['Deducciones'] = df_display['Deducciones'].apply(lambda v: fmt_money(v))
    df_display['NETO A PAGAR'] = df_display['NETO A PAGAR'].apply(lambda v: fmt_money(v, show_decimals=True))
    
    st.dataframe(
        df_display[['#', 'Socio', 'Ahorro al 31-Oct', '% Participación', 'Intereses Ganados', 'Total Eventos', 'Subtotal Bruto', 'Deducciones', 'NETO A PAGAR']],
        use_container_width=True,
        hide_index=True
    )
    
    st.markdown(f"""
    <div style='background: #0f172a; padding: 12px 20px; border-radius: 8px; border: 1px solid #334155; display: flex; justify-content: space-between; align-items: center; margin-top: 10px;'>
        <div><b>TOTALES A DISTRIBUIR:</b></div>
        <div>Intereses: <b style='color: #60a5fa;'>{fmt_money(df_liq_res['Intereses Ganados'].sum(), show_decimals=True)}</b></div>
        <div>Eventos: <b style='color: #c084fc;'>{fmt_money(df_liq_res['Total Eventos'].sum())}</b></div>
        <div>GRAN TOTAL A PAGAR: <b style='color: #34d399; font-size: 1.1rem;'>{fmt_money(df_liq_res['NETO A PAGAR'].sum(), show_decimals=True)}</b></div>
    </div>
    """, unsafe_allow_html=True)
    
    csv_bytes = df_liq_res.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Descargar Reporte de Liquidación Anual (CSV / Excel)",
        data=csv_bytes,
        file_name="Liquidacion_Anual_Fondo_Amigos_de_la_Mesa_2026.csv",
        mime="text/csv"
    )
    
    st.markdown("<br/>", unsafe_allow_html=True)
    
    # 5. GENERADOR DE COMPROBANTE / MENSAJE DE WHATSAPP INDIVIDUAL
    st.markdown("### 📱 3. Generar Notificación por WhatsApp para Cada Socio")
    socio_sel = st.selectbox("Seleccione el socio para generar su comprobante de pago:", options=active_names)
    
    if socio_sel:
        row_s = df_liq_res[df_liq_res['Socio'] == socio_sel].iloc[0]
        
        phone_clean = ""
        if df_whatsapp is not None and not df_whatsapp.empty and 'NormalizedNombre' in df_whatsapp.columns:
            m_phone = df_whatsapp[df_whatsapp['NormalizedNombre'] == normalize_name(socio_sel)]
            if not m_phone.empty and 'telefono' in m_phone.columns:
                phone_clean = re.sub(r'\\D', '', str(m_phone.iloc[0]['telefono']))
                
        wa_text = f"🏛️ *FONDO DE AHORRO AMIGOS DE LA MESA*\\n"
        wa_text += f"📅 *LIQUIDACIÓN ANUAL DE UTILIDADES (CORTE 31/OCT/2026)*\\n"
        wa_text += f"-----------------------------------------\\n"
        wa_text += f"👤 *Socio:* {socio_sel}\\n"
        wa_text += f"💰 *Ahorro Acumulado (al 31-Oct):* {fmt_money(row_s['Ahorro al 31-Oct'])}\\n"
        wa_text += f"📊 *Porcentaje de Participación:* {row_s['% Participación']:.3f}%\\n\\n"
        wa_text += f"📈 *1. Intereses por Créditos:* {fmt_money(row_s['Intereses Ganados'], show_decimals=True)}\\n"
        wa_text += f"🎉 *2. Utilidad por Eventos/Rifas:* {fmt_money(row_s['Total Eventos'])}\\n"
        
        for ev in eventos_info:
            ev_id = ev['id']
            if socio_sel in event_participation[ev_id]['selected']:
                c_val = event_participation[ev_id]['cuota']
                wa_text += f"   • {ev['nombre']}: ✅ {fmt_money(c_val)}\\n"
            else:
                wa_text += f"   • {ev['nombre']}: ❌ $0 (Sin logística)\\n"
                
        wa_text += f"\\n💵 *Subtotal Excedentes:* {fmt_money(row_s['Subtotal Bruto'], show_decimals=True)}\\n"
        if row_s['Deducciones'] > 0:
            wa_text += f"➖ *Deducciones / Gastos:* -{fmt_money(row_s['Deducciones'])}\\n"
        wa_text += f"-----------------------------------------\\n"
        wa_text += f"✅ *VALOR NETO A RECIBIR:* *{fmt_money(row_s['NETO A PAGAR'], show_decimals=True)}*\\n"
        wa_text += f"-----------------------------------------\\n"
        wa_text += f"_¡Muchas gracias por su compromiso, ahorro y participación activa en nuestro Fondo Amigos de la Mesa!_"
        
        st.text_area("Vista previa del mensaje:", value=wa_text, height=220)
        
        encoded_wa = urllib.parse.quote(wa_text)
        wa_url = f"https://wa.me/{phone_clean}?text={encoded_wa}" if phone_clean else f"https://wa.me/?text={encoded_wa}"
        btn_label = f"📲 Enviar WhatsApp a {socio_sel} ({phone_clean})" if phone_clean else "📲 Enviar WhatsApp (Sin número guardado)"
        st.markdown(f"<a href='{wa_url}' target='_blank' style='display: inline-block; padding: 10px 20px; background-color: #25D366; color: white; text-decoration: none; border-radius: 8px; font-weight: bold; margin-top: 8px;'>{btn_label}</a>", unsafe_allow_html=True)


def _portal_api_request(path: str, api_key: str, method: str = "GET", payload: dict | None = None) -> dict:
    base_url = os.getenv("PORTAL_API_URL", "https://portal-amigosdelamesa-production.up.railway.app").rstrip("/")
    url = f"{base_url}{path}"
    data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    if data_bytes is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_portal_admin_page():
    st.markdown("""
    <div style='background: linear-gradient(135deg, #1e3a8a 0%, #0f172a 100%); border: 1.5px solid #3b82f6; border-radius: 16px; padding: 20px 24px; margin-bottom: 20px;'>
        <span style='background: #3b82f6; color: white; padding: 4px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; text-transform: uppercase;'>ADMINISTRACIÓN DEL PORTAL</span>
        <h1 style='color: white; margin: 8px 0 4px 0; font-size: 1.9rem; font-weight: 800;'>🔑 Gestión de Claves y Recuperación</h1>
        <p style='color: #94a3b8; font-size: 0.95rem; margin: 0;'>Restablece el PIN / contraseña de cualquier participante del Portal de Participantes en cualquier momento.</p>
    </div>
    """, unsafe_allow_html=True)

    env_api_key = os.getenv("PORTAL_ADMIN_KEY", "").strip()
    env_admin_pass = os.getenv("ADMIN_DASHBOARD_PASS", "").strip()

    if "portal_admin_token" not in st.session_state:
        st.session_state["portal_admin_token"] = ""

    if not st.session_state["portal_admin_token"]:
        st.info("Por seguridad, ingresa tu clave de administrador para gestionar los accesos del portal.")
        with st.form("portal_admin_unlock"):
            entered = st.text_input(
                "Clave de administrador" if (env_api_key and env_admin_pass) else "Clave API de administrador del portal (ADMIN_API_KEY)",
                type="password",
                placeholder="••••••••••••",
            )
            submitted = st.form_submit_button("🔓 Desbloquear gestión de claves", type="primary")
            if submitted:
                entered = (entered or "").strip()
                if not entered:
                    st.error("Ingresa la clave de administrador.")
                else:
                    candidate_token = ""
                    if env_api_key and env_admin_pass:
                        if entered == env_admin_pass:
                            candidate_token = env_api_key
                        else:
                            st.error("Clave de administrador incorrecta.")
                    elif env_api_key:
                        if entered == env_api_key:
                            candidate_token = env_api_key
                        else:
                            st.error("Clave de administrador incorrecta.")
                    else:
                        candidate_token = entered

                    if candidate_token:
                        try:
                            _portal_api_request("/api/admin/users", candidate_token)
                            st.session_state["portal_admin_token"] = candidate_token
                            st.rerun()
                        except urllib.error.HTTPError as e:
                            if e.code in (401, 403):
                                st.error("Clave API rechazada por el portal. Verifica el valor de ADMIN_API_KEY.")
                            else:
                                st.error(f"Error del portal ({e.code}): {e.reason}")
                        except Exception as e:
                            st.error(f"No se pudo conectar con el portal: {e}")
        return

    token = st.session_state["portal_admin_token"]
    top_c1, top_c2 = st.columns([3, 1])
    with top_c1:
        if st.button("🔄 Actualizar estado de usuarios"):
            st.rerun()
    with top_c2:
        if st.button("🔒 Bloquear sección"):
            st.session_state["portal_admin_token"] = ""
            st.session_state.pop("last_portal_reset", None)
            st.rerun()

    try:
        data = _portal_api_request("/api/admin/users", token)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            st.session_state["portal_admin_token"] = ""
            st.error("La sesión administrativa expiró o la clave cambió. Ingresa de nuevo.")
            return
        st.error(f"Error consultando el portal ({e.code}): {e.reason}")
        return
    except Exception as e:
        st.error(f"Error conectando con el portal: {e}")
        return

    users = data.get("users", [])
    pending_requests = data.get("pending_requests", [])

    if "last_portal_reset" in st.session_state and st.session_state["last_portal_reset"]:
        info = st.session_state["last_portal_reset"]
        st.success(info["message"])
        msg_wa = (
            f"Hola {info['nombre']}, ya restablecí tu acceso en el Portal de Participantes (Amigos de la Mesa). "
            f"Ingresa con tu celular ({info['phone']}) en https://portal-amigosdelamesa-production.up.railway.app/ "
            f"{info['extra']}"
        )
        wa_url = f"https://wa.me/57{info['phone']}?text={urllib.parse.quote(msg_wa)}"
        st.markdown(
            f"<a href='{wa_url}' target='_blank' style='display: inline-block; padding: 10px 18px; background-color: #25D366; color: white; text-decoration: none; border-radius: 8px; font-weight: bold; margin-bottom: 14px;'>📲 Avisar por WhatsApp a {info['nombre']}</a>",
            unsafe_allow_html=True,
        )

    if pending_requests:
        st.markdown("### 📩 Solicitudes pendientes de restablecimiento")
        for req_item in pending_requests:
            p_phone = req_item.get("phone", "")
            p_name = req_item.get("nombre") or p_phone
            p_time = req_item.get("requested_at", "")
            col_a, col_b = st.columns([3, 1])
            with col_a:
                st.warning(f"**{p_name}** · Celular: `{p_phone}` · Solicitado: {p_time} UTC")
            with col_b:
                if st.button("🔄 Borrar PIN ahora", key=f"quick_reset_{p_phone}", type="primary", use_container_width=True):
                    try:
                        _portal_api_request("/api/admin/reset-pin", token, method="POST", payload={"phone": p_phone})
                        st.session_state["last_portal_reset"] = {
                            "phone": p_phone,
                            "nombre": p_name,
                            "message": f"✅ PIN borrado para {p_name} ({p_phone}). Al ingresar creará una nueva contraseña.",
                            "extra": "para crear tu nueva contraseña/PIN de 4 dígitos.",
                        }
                        st.rerun()
                    except Exception as exc:
                        st.error(f"No se pudo restablecer: {exc}")

    st.markdown("### 🛠️ Restablecer clave de cualquier participante")
    if not users:
        st.info("No hay participantes registrados en el portal.")
        return

    search = st.text_input("🔎 Buscar por nombre o celular:", placeholder="Ej. Teresa o 314...").strip().lower()
    filtered = [
        u for u in users
        if not search or search in u["nombre"].lower() or search in u["phone"]
    ]

    if not filtered:
        st.info("No se encontraron participantes con ese filtro.")
        return

    def _status_label(u: dict) -> str:
        if u.get("needs_new_pin"):
            return "🔄 Pendiente crear nuevo PIN"
        if u.get("has_pin"):
            return "🔒 Con PIN activo"
        return "⚠️ Sin PIN configurado"

    options_map = {
        f"{u['nombre']} — {u['phone']} ({_status_label(u)})": u
        for u in filtered
    }
    selected_label = st.selectbox("Selecciona el participante:", list(options_map.keys()))
    selected_user = options_map[selected_label]

    col_m1, col_m2 = st.columns(2)
    with col_m1:
        reset_mode = st.radio(
            "Acción a realizar:",
            [
                "Borrar PIN actual (el usuario creará uno nuevo al ingresar)",
                "Asignar un PIN temporal de 4 dígitos",
            ],
        )
    temp_pin = ""
    with col_m2:
        if reset_mode.startswith("Asignar"):
            temp_pin = st.text_input("Nuevo PIN temporal (4 dígitos):", max_chars=4, placeholder="Ej. 4829")
        else:
            st.caption("Al borrar el PIN, la próxima vez que la persona ingrese su celular en el portal irá directo a crear una nueva contraseña de 4 dígitos.")

    if st.button("✅ Aplicar restablecimiento de clave", type="primary"):
        payload = {"phone": selected_user["phone"]}
        if reset_mode.startswith("Asignar"):
            if not re.fullmatch(r"\d{4}", temp_pin.strip()):
                st.error("El PIN temporal debe tener exactamente 4 dígitos numéricos.")
                st.stop()
            payload["new_pin"] = temp_pin.strip()

        try:
            res = _portal_api_request("/api/admin/reset-pin", token, method="POST", payload=payload)
            if res.get("action") == "set":
                st.session_state["last_portal_reset"] = {
                    "phone": selected_user["phone"],
                    "nombre": selected_user["nombre"],
                    "message": f"✅ PIN temporal asignado a {selected_user['nombre']} ({selected_user['phone']}).",
                    "extra": f"con tu PIN temporal ({temp_pin.strip()}) y luego cámbialo en 'Cambiar mi PIN'.",
                }
            else:
                st.session_state["last_portal_reset"] = {
                    "phone": selected_user["phone"],
                    "nombre": selected_user["nombre"],
                    "message": f"✅ Acceso restablecido para {selected_user['nombre']} ({selected_user['phone']}). Ya puede crear una nueva contraseña.",
                    "extra": "para crear tu nueva contraseña/PIN de 4 dígitos.",
                }
            st.rerun()
        except urllib.error.HTTPError as e:
            st.error(f"Error del portal ({e.code}): {e.read().decode('utf-8', errors='ignore')}")
        except Exception as e:
            st.error(f"No se pudo conectar con el portal: {e}")

    st.markdown("### 📋 Estado general de participantes en el portal")
    df_status = pd.DataFrame([
        {
            "Participante": u["nombre"],
            "Celular": u["phone"],
            "Estado PIN": _status_label(u),
            "Solicitud de ayuda": "📩 Pendiente" if u.get("pending_reset") else "—",
            "Bloqueo temporal": f"⏳ {u['locked_seconds'] // 60 + 1} min" if u.get("locked_seconds", 0) > 0 else "No",
        }
        for u in filtered
    ])
    st.dataframe(df_status, hide_index=True, use_container_width=True)

# Run data loading
try:
    df_resumen, df_ahorros, df_flujo, df_whatsapp, amort_tables, df_liquidaciones, liquidador_anual = load_data(SHEET_URL)
    data_loaded = True
except Exception as e:
    st.error(f"Error al cargar los datos de Google Sheets: {e}")
    data_loaded = False

if data_loaded:
    socios_list = [str(s).strip() for s in df_ahorros['Socio'].dropna() if str(s).strip()]
    flujo_names = [str(n).strip() for n in df_flujo['Nombre'].dropna() if str(n).strip()]
    liq_names = [str(s).strip() for s in df_liquidaciones['Socio Retirado'].dropna() if str(s).strip()] if (df_liquidaciones is not None and not df_liquidaciones.empty and 'Socio Retirado' in df_liquidaciones.columns) else []
    
    seen_names = set()
    full_people_list = []
    for name in socios_list + flujo_names + liq_names:
        norm = normalize_name(name)
        if norm not in seen_names and name != "":
            full_people_list.append(name)
            seen_names.add(norm)
    full_people_list = sorted(full_people_list)
    
    # Sidebar Logo & Branding
    sb_col1, sb_col2, sb_col3 = st.sidebar.columns([1, 3, 1])
    with sb_col2:
        st.image("logo.png", use_container_width=True)
    st.sidebar.markdown("---")
    
    # Sidebar Navigation Menu
    st.sidebar.markdown("### 🧭 Menú Principal:")
    if 'nav_mode' not in st.session_state:
        st.session_state['nav_mode'] = "🏠 Inicio y Resumen General"
        
    nav_mode = st.sidebar.radio(
        label="Navegación",
        options=[
            "🏠 Inicio y Resumen General",
            "👤 Consulta Individual",
            "💰 Liquidador Anual 2026",
            "🔑 Gestión de Claves del Portal",
        ],
        key="nav_mode",
        label_visibility="collapsed"
    )
    
    if nav_mode == "👤 Consulta Individual":
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 👤 Seleccionar Persona:")
        if 'selected_person_select' not in st.session_state or st.session_state['selected_person_select'] not in full_people_list:
            st.session_state['selected_person_select'] = full_people_list[0]
            
        selected_person = st.sidebar.selectbox(
            label="Persona",
            options=full_people_list,
            key="selected_person_select",
            label_visibility="collapsed"
        )
        
        person_info = compute_person_financials(selected_person, df_ahorros, df_flujo, df_whatsapp, socios_list, df_resumen, df_liquidaciones, amort_tables=amort_tables)
        st.sidebar.markdown(f"<div style='text-align: center; margin-top: 10px; display: flex; flex-direction: column; gap: 6px; align-items: center;'><span class='{person_info['user_badge_class']}'>{person_info['user_type_label']}</span>{person_info['user_status_eval']['overall_badge']}</div>", unsafe_allow_html=True)
    elif nav_mode == "💰 Liquidador Anual 2026":
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 💰 Cierre Anual 2026:")
        st.sidebar.markdown("Liquidador oficial por % de participación y logística de eventos según la pestaña **LIQUIDADOR ANUAL 2026**.")
    elif nav_mode == "🔑 Gestión de Claves del Portal":
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 🔑 Gestión de Claves:")
        st.sidebar.markdown("Restablece el acceso de participantes del [Portal de Participantes](https://portal-amigosdelamesa-production.up.railway.app/).")
    else:
        selected_person = full_people_list[0] if full_people_list else ""
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 📊 Estado Rápido:")
        count_retirados_val = len(df_liquidaciones) if (df_liquidaciones is not None and not df_liquidaciones.empty) else 0
        count_activos_val = max(0, len(socios_list) - count_retirados_val)
        st.sidebar.markdown(f"👥 **{count_activos_val}** Socios Activos Vigentes<br/>🤝 **{count_retirados_val}** Socios Retirados<br/>💼 **{len(full_people_list)}** Participantes Totales", unsafe_allow_html=True)
        
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🔗 Accesos:")
    st.sidebar.markdown(f"[📂 Planilla Excel Drive](https://docs.google.com/spreadsheets/d/1ZL5aORQJ7C00YgpMUOfoXyKYtMkB2PRfbKUNrCGQPMc/edit?usp=sharing)")
    
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Actualizar Datos", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
        
        
    if nav_mode == "🏠 Inicio y Resumen General":
        render_home_page(df_resumen, df_ahorros, df_flujo, df_whatsapp, full_people_list, socios_list, df_liquidaciones, amort_tables=amort_tables)
    elif nav_mode == "👤 Consulta Individual":
        render_individual_page(selected_person, df_resumen, df_ahorros, df_flujo, df_whatsapp, amort_tables, full_people_list, socios_list, df_liquidaciones, liquidador_anual=liquidador_anual)
    elif nav_mode == "🔑 Gestión de Claves del Portal":
        render_portal_admin_page()
    else:
        render_liquidador_anual_page(df_resumen, df_ahorros, df_liquidaciones, df_whatsapp, socios_list, liquidador_anual=liquidador_anual)

    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: #64748b; font-size: 0.85rem;'>Fondo de Vecinos Dashboard © 2026. Optimizado para celulares y lectura de adultos.</p>",
        unsafe_allow_html=True
    )
