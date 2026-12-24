from pydantic import BaseModel, ConfigDict


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")
    p: int
    rid: int
    uid: int
    args: dict
