from flask_login import UserMixin

class User(UserMixin):
    def __init__(self, user_id, firstname, lastname, role, property, voucher_sales):
        self.id = user_id
        self.firstname = firstname
        self.lastname = lastname
        self.role = role
        self.property = property
        self.voucher_sales = voucher_sales

    def __repr__(self):
        return f"User(id={self.id}, firstname='{self.firstname}', lastname='{self.lastname}', role='{self.role}' , property='{self.property}', voucher_sales='{self.voucher_sales}')"
