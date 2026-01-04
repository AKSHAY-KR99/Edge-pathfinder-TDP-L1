from typing import TypeVar, Generic

from marshmallow import Schema, fields

T = TypeVar('T')


class TdpResponse(Schema, Generic[T]):
    results = fields.Dict()
    message = fields.Str()
    code = fields.Str()
    success = fields.Boolean()
