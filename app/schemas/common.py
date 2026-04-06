from pydantic import BaseModel, ConfigDict


class MessageResponse(BaseModel):
    message: str


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
