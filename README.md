# Smart City Problem Solver – CivicFix
Windows: extract the ZIP, open the folder containing app.py and requirements.txt in VS Code, then run:
```
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000
Register a citizen, log in and submit a report. Admin login is separate:
admin@smartcity.local / Admin@123
Admin can update report status. Citizen sees updates on refresh. Data is stored in smart_city.db.
Local demonstration only. Set a strong SECRET_KEY and change the demo admin password before deployment.
