from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, func
from app.models import Department, User
import openpyxl
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from io import BytesIO
from datetime import datetime


class ReportController:

    @staticmethod
    async def get_department_stats(session: AsyncSession, current_user: User):
        """
        Получает статистику по численности сотрудников в подразделениях.
        Возвращает список кортежей (название_отдела, количество) и общее число.
        """
        if current_user.role_id == 4:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Работники не имеют доступа к отчетам по численности"
            )

        query = (
            select(
                Department.name,
                func.count(User.id).label('employee_count')
            )
            .outerjoin(User, Department.id == User.department_id)
            .group_by(Department.name)
            .order_by(Department.name)
        )

        if current_user.role_id == 3:
            query = query.where(Department.id == current_user.department_id)

        result = await session.exec(query)
        stats = result.all()  

        total = sum(row[1] for row in stats)

        return {
            "stats": stats,
            "total": total,
            "generated_at": datetime.now().strftime("%d.%m.%Y %H:%M")
        }

    @staticmethod
    def generate_excel(stats_data: dict) -> BytesIO:
        """Генерирует Excel-файл в памяти"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Численность сотрудников"

        # Заголовок отчёта
        ws.merge_cells('A1:B1')
        title_cell = ws['A1']
        title_cell.value = "Отчет по численности сотрудников предприятия"
        title_cell.font = openpyxl.styles.Font(name='Arial', size=14, bold=True)
        title_cell.alignment = openpyxl.styles.Alignment(horizontal='center')

        # Дата формирования
        ws.merge_cells('A2:B2')
        date_cell = ws['A2']
        date_cell.value = f"Сформирован: {stats_data['generated_at']}"
        date_cell.font = openpyxl.styles.Font(name='Arial', size=10, italic=True)
        date_cell.alignment = openpyxl.styles.Alignment(horizontal='center')

        # Шапка таблицы
        ws['A4'] = "Подразделение"
        ws['B4'] = "Количество сотрудников"
        for cell in ['A4', 'B4']:
            ws[cell].font = openpyxl.styles.Font(name='Arial', size=11, bold=True)
            ws[cell].fill = openpyxl.styles.PatternFill(
                start_color="4472C4", end_color="4472C4", fill_type="solid"
            )
            ws[cell].font = openpyxl.styles.Font(name='Arial', size=11, bold=True, color="FFFFFF")
            ws[cell].alignment = openpyxl.styles.Alignment(horizontal='center')

        # Данные
        row_num = 5
        for dept_name, count in stats_data['stats']:
            ws.cell(row=row_num, column=1, value=dept_name)
            ws.cell(row=row_num, column=2, value=count)
            row_num += 1

        # Итоговая строка
        ws.cell(row=row_num, column=1, value="ИТОГО:")
        ws.cell(row=row_num, column=2, value=stats_data['total'])
        for col in [1, 2]:
            cell = ws.cell(row=row_num, column=col)
            cell.font = openpyxl.styles.Font(name='Arial', size=11, bold=True)
            cell.alignment = openpyxl.styles.Alignment(horizontal='center')

        # Ширина колонок
        ws.column_dimensions['A'].width = 35
        ws.column_dimensions['B'].width = 25

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output

    @staticmethod
    def generate_word(stats_data: dict) -> BytesIO:
        """Генерирует Word-файл в памяти"""
        doc = Document()

        # Заголовок
        title = doc.add_heading('Отчет по численности сотрудников', level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Дата формирования
        date_para = doc.add_paragraph()
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = date_para.add_run(f"Сформирован: {stats_data['generated_at']}")
        run.font.size = Pt(10)
        run.font.italic = True

        doc.add_paragraph()  # отступ

        # Таблица
        table = doc.add_table(rows=1, cols=2)
        table.style = 'Light Grid Accent 1'

        # Шапка
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Подразделение'
        hdr_cells[1].text = 'Количество сотрудников'

        # Данные
        for dept_name, count in stats_data['stats']:
            row_cells = table.add_row().cells
            row_cells[0].text = str(dept_name)
            row_cells[1].text = str(count)

        # Итоговая строка
        total_row = table.add_row().cells
        total_row[0].text = 'ИТОГО:'
        total_row[1].text = str(stats_data['total'])
        # Делаем жирным
        for cell in total_row:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True

        output = BytesIO()
        doc.save(output)
        output.seek(0)
        return output