from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60        # 1 hora
    jwt_refresh_expire_days: int = 7    # refresh token: 7 días
    debug: bool = False
    cloudinary_cloud_name: str
    cloudinary_api_key: str
    cloudinary_api_secret: str
    groq_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    ai_provider: str = "groq"
    ai_model: str = "llama-3.3-70b-versatile"

    meta_page_access_token: str = ""
    meta_page_id: str = ""
    meta_webhook_verify_token: str = ""
    meta_app_secret: str = ""
    meta_ig_user_id: str = ""
    meta_ig_access_token: str = ""

    evolution_api_url: str = "http://localhost:8081"
    evolution_api_key: str = ""
    evolution_instance: str = "techsell-wa"
    owner_whatsapp_number: str = ""

    xai_api_key: str = ""

    # Orígenes CORS permitidos (separados por coma).
    # Ejemplo producción: CORS_ORIGINS=https://app.techsell.co,https://www.techsell.co
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5173"

    # Clave de encriptación Fernet para cookies/datos sensibles en BD.
    # DEBE ser distinta de secret_key. Si no se define, se deriva de secret_key
    # con un salt fijo (menos seguro — configura ENCRYPTION_KEY en producción).
    encryption_key: str = ""

    # Contraseña inicial del superadmin — si no se define en .env se genera una
    # aleatoria en el primer arranque y se imprime una sola vez en stdout.
    superadmin_password: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore" 

settings = Settings()