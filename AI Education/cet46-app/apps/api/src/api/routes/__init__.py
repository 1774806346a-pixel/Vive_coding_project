from fastapi import APIRouter

from src.api.routes.ai_explanations import router as ai_explanations_router
from src.api.routes.assessments import router as assessments_router
from src.api.routes.auth import router as auth_router
from src.api.routes.dashboard import router as dashboard_router
from src.api.routes.feedback import router as feedback_router
from src.api.routes.learning_plans import router as learning_plans_router
from src.api.routes.profile import router as profile_router
from src.api.routes.question_attempts import router as question_attempts_router
from src.api.routes.questions import router as questions_router


api_router = APIRouter()
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(profile_router, tags=["profile"])
api_router.include_router(learning_plans_router, tags=["learning_plans"])
api_router.include_router(questions_router, tags=["questions"])
api_router.include_router(question_attempts_router, tags=["attempts"])
api_router.include_router(ai_explanations_router, tags=["ai"])
api_router.include_router(assessments_router, tags=["assessments"])
api_router.include_router(feedback_router, tags=["feedback"])
api_router.include_router(dashboard_router, tags=["dashboard"])
