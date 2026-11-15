from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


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


class GuestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    last_name: str
    first_name: str
    middle_name: str | None
    phone: str
    email: str | None