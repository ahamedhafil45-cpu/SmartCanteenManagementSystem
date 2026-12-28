# Smart Canteen Management System

A complete, fully functional, responsive **Smart Canteen Management System** built with **HTML, CSS, JavaScript**, **Python Flask**, and **MySQL (MySQL Workbench / MySQL Server)**.

The system allows students and customers to browse the menu, customize food orders in real-time, pay online (UPI / Card) or via Cash at Counter, obtain live digital **Token Numbers**, and track order progress. Canteen administration can perform complete CRUD operations on food items, manage student orders through the kitchen, view customer messages, and analyze sales reports.

---

## 1. Technology Stack

- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5, Font Awesome, Chart.js (All assets bundled locally — runs offline without internet dependencies).
- **Backend:** Python 3.10+ & Flask framework (Modular Blueprint architecture).
- **Database:** MySQL Server via `mysql-connector-python` (`smart_canteen` database). The app uses MySQL directly and does not fall back to local storage.

---

## 2. Website URL Links & Routes

Once the application is running (default: `http://localhost:5050` or `http://127.0.0.1:5050`), you can access all pages using the following URL links:

| Page / Feature | URL Link | Access Role | Description |
|---|---|---|---|
| **Home Page** | [http://localhost:5050/](http://localhost:5050/) | Public / All | Hero section, today's popular dishes, categories, how it works, and quick actions. |
| **Login Page** | [http://localhost:5050/login](http://localhost:5050/login) | Public / All | Secure login for both Students and Canteen Admin. Includes one-click demo login buttons. |
| **Registration Page** | [http://localhost:5050/register](http://localhost:5050/register) | Public / All | Student account registration with password strength meter and input validation. |
| **Smart Dashboard** | [http://localhost:5050/dashboard](http://localhost:5050/dashboard) | Logged-in | Automatically redirects to Admin or Student dashboard based on user role. |
| **Student Dashboard** | [http://localhost:5050/student/dashboard](http://localhost:5050/student/dashboard) | Student | Live orders in progress, token queue status, order stats, quick re-order, and chef picks. |
| **Admin Dashboard** | [http://localhost:5050/admin/dashboard](http://localhost:5050/admin/dashboard) | Admin | Today's revenue, order counts, live kitchen queue, hourly sales chart, and top sellers. |
| **Food Menu Page** | [http://localhost:5050/menu](http://localhost:5050/menu) | Student / All | Complete food catalog with live search, category chips, veg/non-veg filter, and sorting. |
| **Customer Order Page** | [http://localhost:5050/order](http://localhost:5050/order) | Student / All | Express ordering page with live bill calculation, item quantity steppers, pickup slot, and payment choice. |
| **My Cart** | [http://localhost:5050/cart](http://localhost:5050/cart) | Student | Interactive shopping cart saved in database, quantity adjustments, and 5% GST breakdown. |
| **Checkout Page** | [http://localhost:5050/checkout](http://localhost:5050/checkout) | Student | Pickup time selection, kitchen instructions, payment gateway preview (UPI, Card, Cash). |
| **Order History** | [http://localhost:5050/orders](http://localhost:5050/orders) | Student | Complete history of customer orders with token slips, items breakdown, status filter, and 1-tap re-order. |
| **Live Order Tracking** | [http://localhost:5050/track](http://localhost:5050/track) | Student | Live order status timeline (Pending → Preparing → Ready → Completed) with auto-refresh every 5s. |
| **View Food Items (Admin)** | [http://localhost:5050/admin/foods](http://localhost:5050/admin/foods) | Admin | Table of all menu items with search, category filter, sold-out toggles, edit and delete buttons. |
| **Add Food Item** | [http://localhost:5050/admin/foods/add](http://localhost:5050/admin/foods/add) | Admin | Form to add new dishes with photo upload, pricing, category, veg/non-veg flag, and prep time. |
| **Update Food Item** | [http://localhost:5050/admin/foods/`<id>`/edit](http://localhost:5050/admin/foods/1/edit) | Admin | Pre-populated form to edit dish details, change price, toggle availability, or update photo. |
| **Delete Food Item** | [http://localhost:5050/admin/foods/`<id>`/delete](http://localhost:5050/admin/foods) | Admin (POST) | Deletion of food items from the menu. Existing order history is safely preserved. |
| **Manage Orders (Admin)** | [http://localhost:5050/admin/orders](http://localhost:5050/admin/orders) | Admin | Kitchen order queue with one-click buttons to advance status (Pending → Preparing → Ready → Completed). |
| **Daily Sales Report** | [http://localhost:5050/admin/reports/daily](http://localhost:5050/admin/reports/daily) | Admin | Date-picker, KPI summaries, hourly & 7-day revenue charts, top items, and CSV export. |
| **Contact Page** | [http://localhost:5050/contact](http://localhost:5050/contact) | Public / All | Canteen hours, campus food court location, contact phone/email, FAQs, and feedback submission form. |
| **Contact Messages (Admin)**| [http://localhost:5050/admin/messages](http://localhost:5050/admin/messages) | Admin | View messages and feedback submitted by students and visitors through the Contact Page. |
| **User Profile** | [http://localhost:5050/profile](http://localhost:5050/profile) | Logged-in | View and update student / admin profile information and change password. |
| **Dev Workspace** | [http://localhost:5050/workspace](http://localhost:5050/workspace) | Admin | Built-in split-screen workspace with live website preview, code editor, and console. |

---

## 3. Demo Login Credentials

The system comes pre-loaded with demonstration accounts for testing:

| Role | Username | Password | Email |
|---|---|---|---|
| **Canteen Admin** | `admin` | `Admin@123` | `admin@smartcanteen.local` |
| **Student** | `student` | `Student@123` | `student@smartcanteen.local` |
| **Student 2** | `karthik` | `Student@123` | `karthik@smartcanteen.local` |

*(The login page features 1-click buttons to auto-fill these demo credentials).*

---

## 4. Database Architecture (MySQL)

Database Name: **`smart_canteen`**

### Required Tables:

1. **`users`** — User registration & login details:
   - `user_id` (PK, Auto-Increment)
   - `username`, `email`, `password_hash` (Secured with Scrypt)
   - `full_name`, `role` (`admin`, `student`)
   - `student_id`, `phone`, `department`, `is_active`, `created_at`

2. **`food_items`** — Food items with pricing and categorization:
   - `food_id` (PK, Auto-Increment)
   - `category_id` (FK to `categories`)
   - `food_name`, `description`, `price` (DECIMAL)
   - `image`, `is_veg`, `is_available`, `is_featured`, `prep_time_min`, `created_at`

3. **`orders`** — Customer order details:
   - `order_id` (PK, Auto-Increment)
   - `order_code` (e.g., `SC10001`), `token_no` (Daily sequential token)
   - `user_id` (FK to `users`)
   - `subtotal`, `tax` (5% GST), `total`
   - `status` (`Pending`, `Preparing`, `Ready`, `Completed`, `Cancelled`)
   - `payment_method` (`Cash`, `UPI`, `Card`), `payment_status` (`Pending`, `Paid`, `Refunded`)
   - `pickup_slot`, `notes`, `created_at`, `updated_at`

4. **`order_items`** — Individual items belonging to each order:
   - `order_item_id` (PK, Auto-Increment)
   - `order_id` (FK to `orders`)
   - `food_id` (FK to `food_items`), `food_name`, `unit_price`, `quantity`, `line_total`

### Supporting Tables:
- **`categories`** — Canteen categories (Breakfast, Meals & Biryani, Fast Food, Snacks, Beverages, Desserts).
- **`cart_items`** — Persistent customer carts saved in MySQL.
- **`payments`** — Transaction records with references and payment details.
- **`order_status_log`** — Audit trail and timestamps for live order tracking.
- **`contact_messages`** — Messages and feedback submitted via the Contact Page.

---

## 5. Installation and Setup Instructions

### Prerequisites
- Python 3.10 or higher installed.
- MySQL Server & MySQL Workbench (or XAMPP / MariaDB) running on your computer.

### Step 1: Open Terminal in Project Directory
In VS Code, open the project's `Smart Canteen` folder, then open its integrated terminal. Run the following commands from that project root.

### Step 2: Create and Activate Virtual Environment
On Windows:
```cmd
python -m venv venv
venv\Scripts\activate
```
On macOS / Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Python Packages
```bash
pip install -r backend/requirements.txt
```

### Step 4: Configure Database Credentials
Open `backend/.env` (or create it by copying `backend/.env.example`). Set `MYSQL_PASSWORD` to your local MySQL `root` password; do not share or commit this file:
```ini
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=smart_canteen
SECRET_KEY=smart-canteen-management-secret-key-2026
FLASK_DEBUG=1
PORT=5050
```
*(If your local MySQL root user has no password, leave `MYSQL_PASSWORD=` empty.)*

### Step 5: Check the Existing MySQL Database
This project is configured to use your existing `smart_canteen` database. Verify the connection and the required columns without changing the database:
```bash
cd backend
python init_db.py --check
```
Do not run `database.sql` against your existing database. It is only for a new, empty database.

### Step 6: Start the Flask Web Server
From the `backend` folder (after Step 5):
```bash
python app.py
```
Or simply double-click **`run.bat`** from the root folder!

Open your web browser and navigate to:
**[http://localhost:5050](http://localhost:5050)**

---

## 6. How to Test CRUD Operations & Order Placement

### 1. Test Customer Order Placement (Create Order)
1. Navigate to **[http://localhost:5050/order](http://localhost:5050/order)**.
2. Select any dish (e.g. Masala Dosa, Filter Coffee) using the `+` stepper.
3. Observe real-time bill calculation: subtotal, 5% GST, and grand total.
4. Choose a pickup slot and payment method (Cash or UPI).
5. Click **Place Customer Order**.
6. The system creates the order in MySQL and redirects you to the printable **Order Confirmation Token Slip** (e.g., Token #3).

### 2. Test Food Item CRUD (Admin)
1. Log in as Admin (`admin` / `Admin@123`) at **[http://localhost:5050/login](http://localhost:5050/login)**.
2. **Read / View:** Go to **[http://localhost:5050/admin/foods](http://localhost:5050/admin/foods)** to view all food items in a searchable table.
3. **Create / Add:** Click **Add food item** or visit **[http://localhost:5050/admin/foods/add](http://localhost:5050/admin/foods/add)**. Fill in name, price, category, upload a photo, and click Save.
4. **Update / Edit:** Click the **Edit** pencil icon on any item. Change its price or description and click Update. Changes are immediately saved in MySQL.
5. **Toggle Availability:** Click the availability switch to mark an item Sold Out or Available.
6. **Delete:** Click the **Delete** trash icon to remove the food item.

### 3. Test Order History & Live Tracking
1. Log in as a Student (`student` / `Student@123`).
2. Visit **[http://localhost:5050/orders](http://localhost:5050/orders)** to see past orders.
3. Click **Track Order** on any active order to see the live preparation stages.
4. In Admin Console (**[http://localhost:5050/admin/orders](http://localhost:5050/admin/orders)**), advance the order status from *Pending* → *Preparing* → *Ready* → *Completed*. The student tracking page updates live!

### 4. Test Contact Page
1. Visit **[http://localhost:5050/contact](http://localhost:5050/contact)**.
2. Submit a message with your name, email, subject, and query.
3. Log in as Admin and visit **[http://localhost:5050/admin/messages](http://localhost:5050/admin/messages)** to view all received contact inquiries.

---

## 7. Automated Test Suite

To run the end-to-end test suite (requires MySQL credentials configured in `backend/.env`; it creates and removes uniquely named test records):

```bash
cd backend
python ..\tests\smoke_test.py
```
