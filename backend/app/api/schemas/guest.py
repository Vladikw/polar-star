from app.core.validators import clean_required_text, validate_phone

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class GuestCreate(BaseModel):
    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    phone: str = Field(min_length=1, max_length=30)
    email: EmailStr | None = None
    consent_pd: bool

    @model_validator(mode="after")
    def validate_consent(self):
        if not self.consent_pd:
            raise ValueError(
                "Необходимо согласие на обработку персональных данных"
            )
        return self

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_names(cls, value: str) -> str:
        return clean_required_text(value)

    @field_validator("middle_name")
    @classmethod
    def clean_middle_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("phone")
    @classmethod
    def validate_phone_field(cls, value: str) -> str:
        return validate_phone(value)


class GuestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_name: str
    first_name: str
    middle_name: str | None
    phone: str
    email: str | None

class GuestUpdate(BaseModel):
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, min_length=1, max_length=30)
    email: EmailStr | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        for field in ("last_name", "first_name", "phone"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Поле {field} не может быть пустым")

        if not self.model_fields_set:
            raise ValueError("Необходимо указать хотя бы одно поле для изменения")

        return self

    @field_validator("last_name", "first_name")
    @classmethod
    def validate_names(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return clean_required_text(value)

    @field_validator("middle_name")
    @classmethod
    def clean_middle_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("phone")
    @classmethod
    def validate_phone_field(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_phone(value)