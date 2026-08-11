import requests

r = requests.post('http://localhost:8000/vapi/webhook', json={
    "message": {
        "type": "functionCall",
        "functionCall": {
            "name": "save_patient_registration",
            "args": {
                "patient_data": '{"first_name": "Test", "last_name": "User", "date_of_birth": "01/01/1990", "sex": "Female", "phone_number": "5555555555", "address_line_1": "123 St", "city": "Miami", "state": "FL", "zip_code": "33101"}'
            }
        }
    }
})

print("STATUS:", r.status_code)
print("RESPONSE:", r.json())