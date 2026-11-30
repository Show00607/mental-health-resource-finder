from flasgger import Swagger
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
swagger = Swagger(
    config={"specs_route": "/apidocs", "swagger_ui": True},
    merge=True,
    template={
        "swagger": "2.0",
        "info": {"title": "Psychology API", "version": "1.0.0"},
    },
)
