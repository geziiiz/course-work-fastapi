from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_session
from app.core.security import get_current_user
from app.models import User
from app.controllers.report_controllers import ReportController

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/department-stats/excel", summary="Отчет по численности (Excel)")
async def get_dept_stats_excel(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Скачивает отчет по численности сотрудников в Excel.
    Доступно: администратор (1), директор (2), руководитель подразделения (3).
    """
    stats_data = await ReportController.get_department_stats(session, current_user)
    file_content = ReportController.generate_excel(stats_data)

    return Response(
        content=file_content.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=department_stats.xlsx"}
    )


@router.get("/department-stats/word", summary="Отчет по численности (Word)")
async def get_dept_stats_word(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    """
    Скачивает отчет по численности сотрудников в Word.
    Доступно: администратор (1), директор (2), руководитель подразделения (3).
    """
    stats_data = await ReportController.get_department_stats(session, current_user)
    file_content = ReportController.generate_word(stats_data)

    return Response(
        content=file_content.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": "attachment; filename=department_stats.docx"}
    )