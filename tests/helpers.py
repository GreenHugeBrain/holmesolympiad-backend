REG = {"first_name": "Nino", "last_name": "Beridze", "age": 15, "grade": 9,
       "email": "nino@test.ge", "password": "secret123"}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}
