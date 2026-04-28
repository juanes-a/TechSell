from pydantic import BaseModel

class FotoProductoRespuesta(BaseModel):
    id: int
    producto_id: int
    url_cloudinary: str
    es_principal: bool
    orden: int

    class Config:
        from_attributes = True