# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from bootstrap import email_bootstrap
from flask_restful import Resource
#from flask_api import status
from flask import request


message_bus = email_bootstrap.bootstrap()


class SendMail(Resource):
    
    def post(self, *args, **kwargs):
        result = message_bus.mail_service.email_controller(request.get_json())
        if result:
            return {"response": 'success', "message": "mail sent"}, 202

        else:
            return {"response": 'failure', "message": result["reject_reason"]}, 400
