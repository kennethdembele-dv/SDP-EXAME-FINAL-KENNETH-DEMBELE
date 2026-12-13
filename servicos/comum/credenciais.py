from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator


class Credenciais(BaseModel):
    utilizador: str = Field(min_length=1, max_length=64)
    palavra_passe: str = Field(min_length=1, max_length=128, repr=False)


class PedidoCadastro(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    utilizador: str = Field(pattern=r"^[a-z][a-z0-9_-]{2,23}$")
    palavra_passe: str = Field(min_length=10, max_length=128, repr=False)
    regiao: Literal["EU", "US"]

    @field_validator("nome", mode="before")
    @classmethod
    def normalizar_nome(cls, valor):
        if isinstance(valor, str):
            return " ".join(valor.split())
        return valor

    @field_validator("utilizador", mode="before")
    @classmethod
    def normalizar_utilizador(cls, valor):
        return valor.strip().lower() if isinstance(valor, str) else valor


class ClienteCadastrado(BaseModel):
    utilizador: str
    nome: str
    regiao: Literal["EU", "US"]
    conta: str
    moeda: str
    saldo_centimos: int


def proteger_validacao(app: FastAPI):
    @app.exception_handler(RequestValidationError)
    async def erro_validacao(request: Request, erro: RequestValidationError):
        if request.url.path.startswith("/api/v1/autenticacao/"):
            detalhe = [{campo: item[campo] for campo in ("loc", "msg", "type")} for item in erro.errors()]
            return JSONResponse({"detail": detalhe}, status_code=422)
        return await request_validation_exception_handler(request, erro)
