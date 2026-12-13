"""InterviewAce: AI-powered adaptive mock interview system."""
import warnings

warnings.filterwarnings("ignore", message=r"Pydantic serializer warnings")
warnings.filterwarnings("ignore", category=UserWarning, module="pydantic")
warnings.filterwarnings("ignore", message=r".*Inferring a stdio transport.*")
