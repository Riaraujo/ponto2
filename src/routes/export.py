from flask import Blueprint, request, jsonify, session, send_file
from src.models.user import db, User, RegistroPonto
from src.routes.auth import require_auth, require_admin
from datetime import datetime, date
from sqlalchemy import and_
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import io
import os
import tempfile

export_bp = Blueprint('export', __name__)

@export_bp.route('/export', methods=['GET'])
@require_auth
def export_data():
    try:
        user_id = session['user_id']
        tipo_usuario = session['tipo_usuario']
        
        # Parâmetros de filtro
        matricula_filtro = request.args.get('matricula')
        data_inicio = request.args.get('data_inicio')
        data_fim = request.args.get('data_fim')
        format_type = request.args.get('format', 'excel')
        
        # Se for admin e especificar matrícula, buscar por outro usuário
        if tipo_usuario in ['rh', 'supervisor', 'gerente'] and matricula_filtro:
            user_filtro = User.query.filter_by(matricula=matricula_filtro).first()
            if not user_filtro:
                return jsonify({'error': 'Usuário não encontrado'}), 404
            user_id = user_filtro.id
            user_name = user_filtro.nome
        else:
            user = User.query.get(user_id)
            user_name = user.nome if user else 'Usuário'

        # Construir query
        query = RegistroPonto.query.filter_by(user_id=user_id)

        if data_inicio:
            try:
                data_inicio_obj = datetime.strptime(data_inicio, '%Y-%m-%d').date()
                query = query.filter(RegistroPonto.data >= data_inicio_obj)
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para data_inicio'}), 400

        if data_fim:
            try:
                data_fim_obj = datetime.strptime(data_fim, '%Y-%m-%d').date()
                query = query.filter(RegistroPonto.data <= data_fim_obj)
            except ValueError:
                return jsonify({'error': 'Formato de data inválido para data_fim'}), 400

        registros = query.order_by(RegistroPonto.data.desc()).all()

        if format_type == 'excel':
            return export_excel(registros, user_name, data_inicio, data_fim)
        elif format_type == 'pdf':
            return export_pdf(registros, user_name, data_inicio, data_fim)
        else:
            return jsonify({'error': 'Formato não suportado'}), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

def export_excel(registros, user_name, data_inicio=None, data_fim=None):
    """Exportar dados para Excel"""
    
    # Criar workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Relatório de Ponto"
    
    # Estilos
    header_font = Font(bold=True, color="000000")
    header_fill = PatternFill(start_color="FFD700", end_color="FFD700", fill_type="solid")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Título
    ws.merge_cells('A1:F1')
    ws['A1'] = f"Relatório de Ponto - {user_name}"
    ws['A1'].font = Font(bold=True, size=16)
    ws['A1'].alignment = Alignment(horizontal='center')
    
    # Período
    if data_inicio or data_fim:
        periodo = f"Período: {data_inicio or 'Início'} até {data_fim or 'Fim'}"
        ws.merge_cells('A2:F2')
        ws['A2'] = periodo
        ws['A2'].alignment = Alignment(horizontal='center')
        start_row = 4
    else:
        start_row = 3
    
    # Cabeçalhos
    headers = ['Data', 'Entrada', 'Saída Almoço', 'Volta Almoço', 'Saída', 'Total Horas']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = border
        cell.alignment = Alignment(horizontal='center')
    
    # Dados
    for row_idx, registro in enumerate(registros, start_row + 1):
        # Data
        ws.cell(row=row_idx, column=1, value=registro.data.strftime('%d/%m/%Y')).border = border
        
        # Horários
        ws.cell(row=row_idx, column=2, value=registro.entrada.strftime('%H:%M') if registro.entrada else '--:--').border = border
        ws.cell(row=row_idx, column=3, value=registro.saida_almoco.strftime('%H:%M') if registro.saida_almoco else '--:--').border = border
        ws.cell(row=row_idx, column=4, value=registro.volta_almoco.strftime('%H:%M') if registro.volta_almoco else '--:--').border = border
        ws.cell(row=row_idx, column=5, value=registro.saida.strftime('%H:%M') if registro.saida else '--:--').border = border
        
        # Total de horas
        total_horas = calculate_total_hours(registro)
        ws.cell(row=row_idx, column=6, value=total_horas).border = border
    
    # Ajustar largura das colunas
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column].width = adjusted_width
    
    # Salvar em arquivo temporário
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
    wb.save(temp_file.name)
    temp_file.close()
    
    return send_file(
        temp_file.name,
        as_attachment=True,
        download_name=f'relatorio_ponto_{user_name}_{datetime.now().strftime("%Y%m%d")}.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

def export_pdf(registros, user_name, data_inicio=None, data_fim=None):
    """Exportar dados para PDF"""
    
    # Criar arquivo temporário
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    
    # Criar documento PDF
    doc = SimpleDocTemplate(temp_file.name, pagesize=A4)
    elements = []
    
    # Estilos
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1  # Center
    )
    
    # Título
    title = Paragraph(f"Relatório de Ponto - {user_name}", title_style)
    elements.append(title)
    
    # Período
    if data_inicio or data_fim:
        periodo = f"Período: {data_inicio or 'Início'} até {data_fim or 'Fim'}"
        periodo_para = Paragraph(periodo, styles['Normal'])
        elements.append(periodo_para)
        elements.append(Spacer(1, 12))
    
    # Dados da tabela
    data = [['Data', 'Entrada', 'Saída Almoço', 'Volta Almoço', 'Saída', 'Total Horas']]
    
    for registro in registros:
        row = [
            registro.data.strftime('%d/%m/%Y'),
            registro.entrada.strftime('%H:%M') if registro.entrada else '--:--',
            registro.saida_almoco.strftime('%H:%M') if registro.saida_almoco else '--:--',
            registro.volta_almoco.strftime('%H:%M') if registro.volta_almoco else '--:--',
            registro.saida.strftime('%H:%M') if registro.saida else '--:--',
            calculate_total_hours(registro)
        ]
        data.append(row)
    
    # Criar tabela
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gold),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(table)
    
    # Construir PDF
    doc.build(elements)
    temp_file.close()
    
    return send_file(
        temp_file.name,
        as_attachment=True,
        download_name=f'relatorio_ponto_{user_name}_{datetime.now().strftime("%Y%m%d")}.pdf',
        mimetype='application/pdf'
    )

def calculate_total_hours(registro):
    """Calcular total de horas trabalhadas"""
    if not registro.entrada or not registro.saida:
        return '--:--'
    
    entrada = datetime.combine(registro.data, registro.entrada)
    saida = datetime.combine(registro.data, registro.saida)
    
    total_minutes = (saida - entrada).total_seconds() / 60
    
    # Subtrair intervalo de almoço
    if registro.saida_almoco and registro.volta_almoco:
        saida_almoco = datetime.combine(registro.data, registro.saida_almoco)
        volta_almoco = datetime.combine(registro.data, registro.volta_almoco)
        almoco_minutes = (volta_almoco - saida_almoco).total_seconds() / 60
        total_minutes -= almoco_minutes
    
    hours = int(total_minutes // 60)
    minutes = int(total_minutes % 60)
    
    return f"{hours:02d}:{minutes:02d}"

