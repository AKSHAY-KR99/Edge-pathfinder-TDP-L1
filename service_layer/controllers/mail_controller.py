import json
import rollbar


class MailController:

    def __init__(self):
        from app import app
        self.requests = app.config['REQUESTS'].req
        self.headers = app.config['JSON_REQUEST_HEADERS']
        self.email_url = app.config['MAIL']

    def email_controller(self, payload):
        try:
            email_response = self.requests.post \
                ('{}/email_service'.format(str(self.email_url)), data=json.dumps(payload),headers= self.headers)
            if email_response.status_code == 200:
                email_response = email_response.json()
                if email_response[0]["status"] == "sent":
                    return {"response": True}

                else:
                    return {"response": False, "reject_reason": email_response[0]["status"]}
            else:
                email_response = email_response.json()
                return {"response": False, "reject_reason": email_response[0]["status"]}

        except Exception as e:
            rollbar.report_exc_info()
            return {"response": False, "reject_reason": "mail not sent"}
