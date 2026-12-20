from pydantic import BaseModel, Field

class RoleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    rights: list[str] = Field(default_factory=list)

class RoleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    rights: list[str] | None = None

class RoleResponse(BaseModel):
    id: int
    title: str
    rights: list[str]

class EmployeeCreate(BaseModel):
    hotel_id: int | None = Field(default=None, gt=0)
    role_id: int = Field(gt=0)
    login: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=128)
    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)

class EmployeeUpdate(BaseModel):
    hotel_id: int | None = Field(default=None, gt=0)
    role_id: int | None = Field(default=None, gt=0)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    password: str | None = Field(default=None, min_length=6, max_length=128)

class EmployeeResponse(BaseModel):
    id: int
    hotel_id: int | None
    hotel_name: str | None
    role_id: int
    role_title: str
    login: str
    last_name: str
    first_name: str
    middle_name: str | None
    is_blocked: bool