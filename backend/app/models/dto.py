"""API payloads (camelCase on the wire)."""
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


class Dto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class LabelsDto(Dto):
    calendar_prefix: str = Field(max_length=100)
    cancelled_suffix: str = Field(max_length=100)
    teacher_label: str = Field(max_length=100)
    unknown_subject: str = Field(max_length=100)


class KidDto(Dto):
    name: str = Field(max_length=100)
    server: str = Field(max_length=200)
    school: str = Field(max_length=200)
    username: str = Field(max_length=200)
    # Empty/absent on PUT = keep the stored password. Never returned by GET.
    password: str | None = Field(default=None, max_length=500)
    student: str = Field(default="self", max_length=20)


class KidOutDto(Dto):
    name: str
    server: str
    school: str
    username: str
    student: str
    has_password: bool


class ConfigOutDto(Dto):
    timezone: str
    labels: LabelsDto
    kids: list[KidOutDto]


class ConfigInDto(Dto):
    timezone: str = Field(max_length=64)
    labels: LabelsDto
    kids: list[KidDto] = Field(max_length=20)


class DiagnosticDto(Dto):
    level: str  # error | warning
    field: str
    message: str


class ConfigSaveResultDto(Dto):
    saved: bool
    diagnostics: list[DiagnosticDto]
    config: ConfigOutDto | None = None


class SyncRequestDto(Dto):
    week: int | None = Field(default=None, ge=0, le=12)
    weeks: int = Field(default=1, ge=1, le=8)
    keep_past: bool = False
    prune_all: bool = False
    confirm_prune_all: bool = False

    @model_validator(mode="after")
    def _guard_prune_all(self):
        if self.prune_all and not self.confirm_prune_all:
            raise ValueError("pruneAll deletes manual events too; set confirmPruneAll=true to proceed")
        return self


class DryRunRequestDto(Dto):
    week: int | None = Field(default=None, ge=0, le=12)
    weeks: int = Field(default=1, ge=1, le=8)


class RunStartedDto(Dto):
    run_id: str
