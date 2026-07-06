from fastapi import FastAPI, Request, HTTPException, status, Query
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from datetime import datetime

app = FastAPI()

tasks_db = [
    {
        "id": 1, 
        "title": "Thiet ke database Shop AI", 
        "description": "Xay dung bang va toi uu index", 
        "assignee": "QuyDev", 
        "priority": 1, 
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2, 
        "title": "Code bo API Authen", 
        "description": "Trien khai filter verify JWT token", 
        "assignee": "FixerQ", 
        "priority": 2, 
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(..., min_length=1)

def create_unified_response(status_code, message, data=None, error=None, path=""):
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "timestamp": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "path": path
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return create_unified_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        error="ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        path=request.url.path
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    msg = exc.detail.split(": ")[1] if ": " in exc.detail else exc.detail
    return create_unified_response(
        status_code=exc.status_code,
        message="Lỗi: " + msg,
        error=exc.detail,
        path=request.url.path
    )

@app.exception_handler(Exception)
async def global_runtime_exception_handler(request: Request, exc: Exception):
    return create_unified_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Hệ thống gặp sự cố bất ngờ. Vui lòng liên hệ quản trị viên!",
        error="ERR-SYS-500: Internal server error. " + str(exc),
        path=request.url.path
    )

def calculate_team_metrics():
    total_tasks = len(tasks_db)
    if total_tasks == 0:
        return (0, 0, 0.0)
    
    completed_tasks = sum(1 for t in tasks_db if t["status"] == "done")
    completion_rate = round((completed_tasks / total_tasks) * 100, 2)
    return (total_tasks, completed_tasks, completion_rate)

@app.get("/tasks")
async def get_all_tasks(request: Request, status_query: str = Query(None, alias="status")):
    filtered_tasks = tasks_db
    if status_query:
        filtered_tasks = [t for t in tasks_db if str(t["status"]).lower() == status_query.lower()]
        
    return create_unified_response(
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách công việc thành công!",
        data=filtered_tasks,
        path=request.url.path
    )

@app.post("/tasks")
async def create_task(request: Request, task_in: TaskCreateSchema):
    for t in tasks_db:
        if str(t["title"]).strip().lower() == task_in.title.strip().lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ERR-TASK-01: Task conflict: Title field duplicates an existing record."
            )
            
    max_id = max([int(t["id"]) for t in tasks_db]) if tasks_db else 0
    new_task = {
        "id": max_id + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    }
    tasks_db.append(new_task)
    
    return create_unified_response(
        status_code=status.HTTP_201_CREATED,
        message="Khởi tạo công việc mới thành công!",
        data=new_task,
        path=request.url.path
    )

@app.put("/tasks/{task_id}")
async def update_task_status(request: Request, task_id: int, status_in: TaskStatusUpdateSchema):
    target_task = None
    for t in tasks_db:
        if t["id"] == task_id:
            target_task = t
            break
            
    if not target_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ERR-TASK-03: Task not found with the provided identifier."
        )
        
    if target_task["status"] == "done":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ERR-TASK-04: Operation block: Cannot update status for an already completed task."
        )
        
    target_task["status"] = status_in.status
    
    return create_unified_response(
        status_code=status.HTTP_200_OK,
        message="Cập nhật tiến độ công việc thành công!",
        data=target_task,
        path=request.url.path
    )

@app.get("/tasks/analytics/dashboard")
async def get_dashboard_analytics(request: Request):
    total, completed, rate = calculate_team_metrics()
    
    return create_unified_response(
        status_code=status.HTTP_200_OK,
        message="Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data={
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate_percentage": rate
        },
        path=request.url.path
    )