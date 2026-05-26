ESADI TAILORS - TV DISPLAY + ROLE USERS UPDATE
================================================

Meka replacement update package ekak.

IMPORTANT:
---------
Oba upload kare app.py saha database files tika witharai. templates/static folders upload wela nathi nisa, me ZIP eka oyage existing Esadi Tailors project folder ekata replace karanna use karanna. Existing project folder eke templates/static folders thiyenna one.

Add karapu dewal:
-----------------
1. TV Display route add kala:
   http://127.0.0.1:5000/tv-display
   or
   http://127.0.0.1:5000/tv

2. TV display eke pennanne:
   - Active Orders
   - Due Today
   - Overdue
   - Delivered
   - Customers
   - Order list

3. TV display eke income / payment amount / balance amount pennanne ne.

4. Sales dashboard route add kala:
   http://127.0.0.1:5000/sales-dashboard
   Me dashboard eketh income card ne. Orders, Customers, Payments buttons thiyenawa.

Default login users:
--------------------
Admin:
  username: admin
  password: admin123

Sales:
  username: sales
  password: sales123

Customer:
  username: customer
  password: customer123

Role access:
------------
Admin - full access, settings/delete allowed.
Sales - orders/customers/payments manage karanna puluwan, income dashboard nathuwa sales dashboard enawa.
Customer - TV display/order display only.

How to install:
---------------
1. ZIP eka extract karanna.
2. app.py file eka oyage existing Esadi Tailors project folder eke app.py replace karanna.
3. esadi_tailors.db file eka replace karanna one nam replace karanna. Existing data thiyenawanam backup ekak ganna.
4. run.bat or python app.py run karanna.
5. Browser eke open karanna:
   http://127.0.0.1:5000/tv-display

TV ekata ganna:
----------------
Computer eke browser eken /tv-display open karala HDMI/second display walata move karanna. Browser full screen karanna F11 press karanna.

Security note:
--------------
Online deploy karanawanam admin123/sales123/customer123 passwords wenas karanna. .env.example eke SALES_PASSWORD and CUSTOMER_PASSWORD values update karanna.
