# Routes:
"""
/cert/<id>/<Acsesstoken>
Gets the Cert info, only shows if the Acsesstoken is valid for the given ID, otherwise returns 404. Also has a options to view full details if the password is entered correctly.
/cert/<id>/<Acsesstoken>/details 
[POST] returns full cert details if password is correct.
/admin/login
Admin login route
/admin/certs
Lists all certs and enables editing them. Admin only route.
/admin/cert/<id>
View and edit a specific cert. Admin only route.
/admmin/cert/<id>/qr
Generates and returns a QR with acsess token in url for the cert. Admin only route.
/admin/cert/<id>/delete
Deletes a specific cert. Admin only route.
/admin/cert/new
Create a new cert. Admin only route.
/admin/logout
Logs out the admin user.
"""
# Models:
"""
Cert:
ID - Unique identifier for the cert, 32 character string.
Acsesstoken - Token required to access the cert information, 64 character string.
Status - Current status of the cert (e.g., "valid", "expired", "In Progress", "Hold").
Abschlussdatum - Date of completion of the cert.
Passwort - Password required to view full cert details, hashed for security & salted, 6 Characters randomly generated.
Name - Name of the cert holder.
Abschluss - Weiterbildungs richtung des Zertifikats.
Type - Type of cert, "CAS", "DAS", "MAS".
Geburtsdatum - Birthdate of the cert holder.
Admin:
Username - Admin username.
Password - Admin password, hashed for security & salted.
"""
# Temp
OESSiv