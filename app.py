import os
import csv
import io
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from flask import Flask
from flask_cors import CORS  # <--- Correction: Missing import
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date, timedelta, timezone  # <--- Correction: Missing timezone
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, declarative_base

# --- Database Setup (using a 'dummy' app for context) ---

app = Flask(__name__)
CORS(app)  # This now works

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'gym.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

Base = declarative_base()
db = SQLAlchemy(app, model_class=Base)

# --- Pre-defined Dictionaries ---

MEMBERSHIP_PRICES = {
    'basic': 50.00,
    'premium': 80.00,
    'pro': 120.00
}
WORKOUT_ROUTINES = {
    'basic': {
        'Day 1 (Full Body)': 'Squats: 3x12, Push-ups: 3x10, Rows: 3x12, Plank: 3x60s',
        'Day 2 (Full Body)': 'Deadlifts: 3x10, OHP: 3x10, Pull-ups: 3xAMRAP, Crunches: 3x20',
        'Day 3 (Full Body)': 'Lunges: 3x12, Bench Press: 3x10, Rows: 3x12, Leg Raises: 3x20',
    },
    'premium': {
        'Day 1 (Push)': 'Bench Press: 4x10, OHP: 3x12, Incline DB Press: 3x12, Tricep Pushdowns: 3x15, Lat Raises: 3x15',
        'Day 2 (Pull)': 'Deadlifts: 4x8, Pull-ups: 4xAMRAP, DB Rows: 3x12, Bicep Curls: 3x15, Face Pulls: 3x15',
        'Day 3 (Legs)': 'Squats: 4x10, Leg Press: 3x15, RDLs: 3x12, Leg Curls: 3x15, Calf Raises: 4x20',
        'Day 4 (Upper)': 'Incline Bench: 3x12, T-Bar Row: 3x12, Lat Pulldown: 3x15, DB Curls: 3x15, Skullcrushers: 3x15'
    },
    'pro': {
        'Day 1 (Chest/Tris)': 'Bench Press: 5x5, Incline DB Press: 4x12, Dips: 4xAMRAP, Tricep Pushdowns: 4x15, Cable Flys: 3x20',
        'Day 2 (Back/Bis)': 'Weighted Pull-ups: 5x5, Pendlay Rows: 4x10, Lat Pulldowns: 4x12, Preacher Curls: 4x15, Hammer Curls: 4x15',
        'Day 3 (Legs)': 'Squats: 5x5, RDLs: 4x12, Leg Press: 4x15, Leg Curls: 4x15, Leg Extensions: 4x20, Calf Raises: 5x20',
        'Day 4 (Shoulders/Abs)': 'OHP: 5x5, Lat Raises: 5x15, Rear Delt Flys: 5x15, Shrugs: 4x12, Cable Crunches: 4x20, Leg Raises: 4x20',
        'Day 5 (Full Body)': 'Deadlifts: 5x5, Incline Bench: 3x12, DB Rows: 3x12, Lunges: 3x15, Bicep Curls: 3x15, Tricep Pushdowns: 3x15'
    }
}


# -------------------------------------------
# MODELS
# -------------------------------------------

class Member(db.Model):
    __tablename__ = 'member'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    membership_type = db.Column(db.String(50), nullable=False)
    last_check_in = db.Column(db.DateTime, nullable=True)
    membership_expiry = db.Column(db.Date, nullable=True)
    password = db.Column(db.String(128), nullable=True)
    bmi = db.Column(db.Float, nullable=True)
    trainer_id = db.Column(db.Integer, db.ForeignKey('trainer.id'), nullable=True)

    # Relationships
    trainer = db.relationship('Trainer', backref=db.backref('members', lazy=True))
    workout_plans = db.relationship('WorkoutPlan', backref='member', lazy=True, cascade="all, delete-orphan")
    payments = db.relationship('Payment', backref='member', lazy=True, cascade="all, delete-orphan")
    activity_logs = db.relationship('ActivityLog', backref='member', lazy=True, cascade="all, delete-orphan")
    health_logs = db.relationship('HealthLog', backref='member', lazy=True, cascade="all, delete-orphan")

class Trainer(db.Model):
    __tablename__ = 'trainer'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100))
    contact = db.Column(db.String(50))

class WorkoutPlan(db.Model):
    __tablename__ = 'workout_plan'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    day = db.Column(db.String(50))
    exercises = db.Column(db.Text)
    # <--- Correction: Use modern, timezone-aware datetime
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Payment(db.Model):
    __tablename__ = 'payment'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_date = db.Column(db.Date, default=date.today)
    next_due = db.Column(db.Date)

class ActivityLog(db.Model):
    __tablename__ = 'activity_log'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    # <--- Correction: Use modern, timezone-aware datetime
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class HealthLog(db.Model):
    __tablename__ = 'health_log'  # <--- Correction: Added tablename
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    log_date = db.Column(db.Date, default=date.today)
    weight = db.Column(db.Float, nullable=False)
    body_fat_percent = db.Column(db.Float, nullable=True)
    bmi = db.Column(db.Float, nullable=True)


# -------------------------------------------
# MAIN TKINTER APPLICATION
# -------------------------------------------

class GymApp:
    def __init__(self, root):
        self.root = root
        root.title("Gym Management System")
        root.geometry("1000x700")

        self.notebook = ttk.Notebook(root)
        
        # --- Create Tabs ---
        self.stats_tab = ttk.Frame(self.notebook, padding=10)
        self.members_tab = ttk.Frame(self.notebook, padding=10)
        self.trainers_tab = ttk.Frame(self.notebook, padding=10)
        self.reports_tab = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.stats_tab, text='Dashboard')
        self.notebook.add(self.members_tab, text='Members')
        self.notebook.add(self.trainers_tab, text='Trainers')
        self.notebook.add(self.reports_tab, text='Reports')
        
        self.notebook.pack(expand=True, fill='both')

        # --- Populate Tabs ---
        self.create_stats_widgets()
        self.create_member_widgets()
        self.create_trainer_widgets()
        self.create_reports_widgets()

        # --- Initial Data Load ---
        self.refresh_stats()
        self.refresh_member_list()
        self.refresh_trainer_list()

    # -------------------------------------------
    # 📊 DASHBOARD TAB
    # -------------------------------------------
    def create_stats_widgets(self):
        stats_frame = ttk.LabelFrame(self.stats_tab, text="Live Statistics")
        stats_frame.pack(fill='x', padx=5, pady=5)

        self.total_members_var = tk.StringVar(value="Total Members: 0")
        self.checked_in_var = tk.StringVar(value="Checked In Today: 0")
        self.expired_var = tk.StringVar(value="Expired Memberships: 0")
        self.avg_bmi_var = tk.StringVar(value="Average BMI: 0")

        ttk.Label(stats_frame, textvariable=self.total_members_var, font=("Arial", 14)).pack(pady=5)
        ttk.Label(stats_frame, textvariable=self.checked_in_var, font=("Arial", 14)).pack(pady=5)
        ttk.Label(stats_frame, textvariable=self.expired_var, font=("Arial", 14)).pack(pady=5)
        ttk.Label(stats_frame, textvariable=self.avg_bmi_var, font=("Arial", 14)).pack(pady=5)
        
        ttk.Button(stats_frame, text="Refresh Stats", command=self.refresh_stats).pack(pady=10)

    def refresh_stats(self):
        """Gets dashboard stats."""
        try:
            with app.app_context():
                total_members = db.session.scalar(db.select(db.func.count(Member.id)))
                today = date.today()
                
                # <--- Correction: Robust DateTime filtering for "today"
                start_of_today = datetime(today.year, today.month, today.day, 0, 0, 0)
                end_of_today = datetime(today.year, today.month, today.day, 23, 59, 59)
                
                checked_in_today = db.session.scalar(
                    db.select(db.func.count(Member.id)).filter(
                        Member.last_check_in >= start_of_today,
                        Member.last_check_in <= end_of_today
                    )
                )
                
                expired_memberships = db.session.scalar(
                    db.select(db.func.count(Member.id)).filter(
                        Member.membership_expiry != None, 
                        Member.membership_expiry < today
                    )
                )
                
                avg_bmi_scalar = db.session.scalar(db.select(db.func.avg(Member.bmi)))
                avg_bmi = round(avg_bmi_scalar, 2) if avg_bmi_scalar else 0
            
            self.total_members_var.set(f"Total Members: {total_members}")
            self.checked_in_var.set(f"Checked In Today: {checked_in_today}")
            self.expired_var.set(f"Expired Memberships: {expired_memberships}")
            self.avg_bmi_var.set(f"Average BMI: {avg_bmi}")

        except Exception as e:
            messagebox.showerror("Error", f"Could not load stats: {e}")

    # -------------------------------------------
    # 🧑 MEMBERS TAB
    # -------------------------------------------
    def create_member_widgets(self):
        # --- Form for adding/updating members ---
        form_frame = ttk.LabelFrame(self.members_tab, text="Add/Update Member")
        form_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(form_frame, text="Name:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.member_name_entry = ttk.Entry(form_frame, width=40)
        self.member_name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Email:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.member_email_entry = ttk.Entry(form_frame, width=40)
        self.member_email_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Membership:").grid(row=0, column=2, padx=5, pady=5, sticky='w')
        self.member_type_combo = ttk.Combobox(form_frame, values=['basic', 'premium', 'pro'], state='readonly')
        self.member_type_combo.grid(row=0, column=3, padx=5, pady=5)
        self.member_type_combo.set('basic')
        
        ttk.Label(form_frame, text="Expiry (YYYY-MM-DD):").grid(row=1, column=2, padx=5, pady=5, sticky='w')
        self.member_expiry_entry = ttk.Entry(form_frame)
        self.member_expiry_entry.grid(row=1, column=3, padx=5, pady=5)

        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=2, column=0, columnspan=4, pady=5)
        ttk.Button(button_frame, text="Add Member", command=self.add_member).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Selected", command=self.update_member).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_member_form).pack(side=tk.LEFT, padx=5)


        # --- List of members ---
        list_frame = ttk.LabelFrame(self.members_tab, text="Member List")
        list_frame.pack(fill='both', expand=True, padx=5, pady=5)

        cols = ('id', 'name', 'email', 'type', 'expiry', 'last_check_in', 'bmi', 'trainer')
        self.member_tree = ttk.Treeview(list_frame, columns=cols, show='headings')
        for col in cols:
            self.member_tree.heading(col, text=col.replace('_', ' ').capitalize())
            self.member_tree.column(col, width=110, anchor=tk.W)
        
        self.member_tree.column('email', width=180)
        self.member_tree.column('name', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.member_tree.yview)
        self.member_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.member_tree.pack(fill='both', expand=True)
        
        self.member_tree.bind('<<TreeviewSelect>>', self.on_member_select)

        # --- Member Actions Frame ---
        action_frame = ttk.LabelFrame(self.members_tab, text="Actions on Selected Member")
        action_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(action_frame, text="Refresh List", command=self.refresh_member_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Delete Selected", command=self.delete_member).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Check-In Selected", command=self.check_in_member).pack(side=tk.LEFT, padx=5)
        
        # --- Trainer Assignment ---
        ttk.Label(action_frame, text="Assign Trainer:").pack(side=tk.LEFT, padx=(10, 0))
        self.trainer_assign_combo = ttk.Combobox(action_frame, state='readonly', width=20)
        self.trainer_assign_combo.pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Assign", command=self.assign_trainer).pack(side=tk.LEFT, padx=5)
        
        # --- Health/Workout Frame ---
        health_frame = ttk.LabelFrame(self.members_tab, text="Health & Workout")
        health_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(health_frame, text="Weight (kg):").pack(side=tk.LEFT, padx=5)
        self.weight_entry = ttk.Entry(health_frame, width=8)
        self.weight_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(health_frame, text="Height (cm):").pack(side=tk.LEFT, padx=5)
        self.height_entry = ttk.Entry(health_frame, width=8)
        self.height_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(health_frame, text="Calculate BMI & Log", command=self.update_bmi).pack(side=tk.LEFT, padx=5)
        ttk.Button(health_frame, text="Generate Workout Plan", command=self.generate_workout).pack(side=tk.LEFT, padx=5)
        ttk.Button(health_frame, text="Get Diet Plan", command=self.diet_recommendation).pack(side=tk.LEFT, padx=5)

    def get_selected_member_id(self):
        """Helper to get the ID of the selected member in the tree."""
        try:
            selected_item = self.member_tree.focus()
            if not selected_item:
                messagebox.showwarning("No Selection", "Please select a member from the list first.")
                return None
            item_data = self.member_tree.item(selected_item)
            return item_data['values'][0] # ID is the first column
        except Exception as e:
            messagebox.showerror("Error", f"Could not get selected member: {e}")
            return None

    def clear_member_form(self):
        self.member_name_entry.delete(0, tk.END)
        self.member_email_entry.delete(0, tk.END)
        self.member_expiry_entry.delete(0, tk.END)
        self.member_type_combo.set('basic')
        if self.member_tree.focus():
            self.member_tree.selection_remove(self.member_tree.focus()) # Deselect
        
    def on_member_select(self, event):
        """Loads selected member's data into the form."""
        selected_item = self.member_tree.focus()
        if not selected_item:
            return
            
        item = self.member_tree.item(selected_item)['values']
        
        self.clear_member_form()
        self.member_name_entry.insert(0, item[1]) # name
        self.member_email_entry.insert(0, item[2]) # email
        self.member_type_combo.set(item[3]) # type
        if item[4] and item[4] != 'N/A':
            self.member_expiry_entry.insert(0, item[4]) # expiry

    def refresh_member_list(self):
        """Gets all members."""
        try:
            # Clear existing tree
            for item in self.member_tree.get_children():
                self.member_tree.delete(item)
                
            with app.app_context():
                members = db.session.scalars(
                    db.select(Member).options(joinedload(Member.trainer))
                ).all()
                
                for member in members:
                    trainer_name = member.trainer.name if member.trainer else 'N/A'
                    expiry = member.membership_expiry.isoformat() if member.membership_expiry else 'N/A'
                    check_in = member.last_check_in.isoformat() if member.last_check_in else 'N/A'
                    bmi = member.bmi if member.bmi else 'N/A'
                    
                    self.member_tree.insert('', tk.END, values=[
                        member.id, member.name, member.email, member.membership_type,
                        expiry, check_in, bmi, trainer_name
                    ])
        except Exception as e:
            messagebox.showerror("Error", f"Could not load members: {e}")

    def add_member(self):
        """Adds a new member."""
        name = self.member_name_entry.get()
        email = self.member_email_entry.get()
        mem_type = self.member_type_combo.get()
        expiry_str = self.member_expiry_entry.get()

        if not name or not email or not mem_type:
            messagebox.showerror("Error", "Missing required fields: name, email, membership_type")
            return

        try:
            with app.app_context():
                new_member = Member(
                    name=name,
                    email=email,
                    membership_type=mem_type
                )
                
                expiry_date = None
                if expiry_str:
                    expiry_date = date.fromisoformat(expiry_str)
                    new_member.membership_expiry = expiry_date
                
                db.session.add(new_member)
                db.session.commit() # Commit to get new_member.id

                # --- Auto-Payment Generation ---
                membership_cost = MEMBERSHIP_PRICES.get(new_member.membership_type, 0.0)
                
                if expiry_date:
                    next_due_date = expiry_date
                else:
                    next_due_date = date.today() + timedelta(days=30)
                    # Also set the expiry date on the member if it wasn't provided
                    new_member.membership_expiry = next_due_date

                initial_payment = Payment(
                    member_id=new_member.id,
                    amount=membership_cost,
                    payment_date=date.today(),
                    next_due=next_due_date
                )
                db.session.add(initial_payment)
                
                db.session.add(ActivityLog(member_id=new_member.id, action='registered'))
                db.session.add(ActivityLog(member_id=new_member.id, action=f'billed ${membership_cost}'))
                
                db.session.commit()
            
            messagebox.showinfo("Success", f"Member {name} added successfully!")
            self.clear_member_form()
            self.refresh_member_list()
            self.refresh_stats()

        except IntegrityError:
            db.session.rollback()
            messagebox.showerror("Error", "Email already exists")
        except ValueError:
            db.session.rollback()
            messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD.")
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_member(self):
        """Updates an existing member."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                member.name = self.member_name_entry.get()
                member.email = self.member_email_entry.get()
                member.membership_type = self.member_type_combo.get()
                
                expiry_str = self.member_expiry_entry.get()
                if expiry_str:
                    member.membership_expiry = date.fromisoformat(expiry_str)
                else:
                    member.membership_expiry = None

                db.session.commit()
            
            messagebox.showinfo("Success", "Member updated successfully!")
            self.clear_member_form()
            self.refresh_member_list()

        except IntegrityError:
            db.session.rollback()
            messagebox.showerror("Error", "Email already exists")
        except ValueError:
            db.session.rollback()
            messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD.")
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_member(self):
        """Deletes a member."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return

        if not messagebox.askyesno("Confirm", "Are you sure you want to delete this member? This will delete all their payments, logs, and workout plans."):
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                db.session.delete(member)
                db.session.commit()
                
            messagebox.showinfo("Success", "Member deleted.")
            self.refresh_member_list()
            self.refresh_stats()
            
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def check_in_member(self):
        """Logs a member check-in."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                # <--- Correction: Use modern, timezone-aware datetime
                member.last_check_in = datetime.now(timezone.utc)
                db.session.add(ActivityLog(member_id=member.id, action='checked_in'))
                db.session.commit()
            
            messagebox.showinfo("Success", f"{member.name} checked in.")
            self.refresh_member_list()
            self.refresh_stats()

        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_bmi(self):
        """Calculates and updates BMI, and creates a HealthLog entry."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return

        weight_str = self.weight_entry.get()
        height_str = self.height_entry.get()
        
        if not weight_str or not height_str:
            messagebox.showerror("Error", "Weight and height are required")
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                weight_f = float(weight_str)
                height_f = float(height_str)
                if height_f <= 0:
                    messagebox.showerror("Error", "Height must be greater than 0")
                    return
                
                bmi = round(weight_f / ((height_f / 100) ** 2), 2)
                
                member.bmi = bmi
                
                new_log = HealthLog(
                    member_id=member.id,
                    weight=weight_f,
                    bmi=bmi,
                    log_date=date.today()
                )
                db.session.add(new_log)
                db.session.commit()
            
            category = "Underweight" if bmi < 18.5 else "Normal" if bmi < 25 else "Overweight" if bmi < 30 else "Obese"
            messagebox.showinfo("BMI Calculated", f"BMI: {bmi}\nCategory: {category}\n\nHealth progress has been logged.")
            self.refresh_member_list()
            self.refresh_stats()
            self.weight_entry.delete(0, tk.END)
            self.height_entry.delete(0, tk.END)
            
        except ValueError:
            db.session.rollback()
            messagebox.showerror("Error", "Invalid weight or height. Must be numbers.")
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def generate_workout(self):
        """Auto-generates a workout plan."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return

        if not messagebox.askyesno("Confirm", "This will delete and replace the member's current workout plan. Continue?"):
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                # <--- Correction: Modern SQLAlchemy relationship update
                # This is cleaner. `cascade="all, delete-orphan"` deletes old plans.
                member.workout_plans = []
                
                # 2. Get new plan
                routine_key = member.membership_type or 'basic'
                routine = WORKOUT_ROUTINES.get(routine_key, WORKOUT_ROUTINES['basic'])
                
                plan_details = []
                # 3. Create new plan entries
                for day, exercises in routine.items():
                    plan = WorkoutPlan(
                        day=day,
                        exercises=exercises
                    )
                    # Add to the member's list directly
                    member.workout_plans.append(plan) 
                    plan_details.append(f"{day}:\n{exercises}\n")
                
                db.session.commit()
            
            messagebox.showinfo("Workout Generated", 
                f"Generated {len(plan_details)} workout days for {member.name}:\n\n" + "\n".join(plan_details))

        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def diet_recommendation(self):
        """Generates a diet recommendation."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return
            
        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                if not member.bmi:
                    messagebox.showerror("Error", "BMI not available. Please calculate BMI first.")
                    return

                if member.bmi < 18.5:
                    base_plan = "Focus on calorie surplus: High-protein meals, 5-6 small meals a day, include nuts, dairy, and healthy carbs."
                elif member.bmi < 25:
                    base_plan = "Focus on maintenance: Balanced diet with lean protein, veggies, fruits, and whole grains."
                elif member.bmi < 30:
                    base_plan = "Focus on slight calorie deficit: Low-carb diet, more veggies, avoid sugar and fried foods."
                else:
                    base_plan = "Focus on calorie deficit: Strict calorie control, high fiber, portion control, and daily cardio."
                
                member_type = member.membership_type or 'basic' 
                
                if member_type == 'pro':
                    enhancement = "Pro enhancement: Includes gourmet meal prep recipes and supplement guidance."
                elif member_type == 'premium':
                    enhancement = "Premium enhancement: Includes weekly shopping lists and snack ideas."
                else:
                    enhancement = "Basic plan: Focus on foundational nutrition."
                
                final_plan = f"({member_type.capitalize()} Plan)\n\nBMI CATEGORY: {member.bmi}\n\n{base_plan}\n\n{enhancement}"
            
            # Show in a popup
            messagebox.showinfo(f"Diet Plan for {member.name}", final_plan)

        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")


    # -------------------------------------------
    # 🏋️ TRAINERS TAB
    # -------------------------------------------
    def create_trainer_widgets(self):
        # --- Form for adding trainers ---
        form_frame = ttk.LabelFrame(self.trainers_tab, text="Add Trainer")
        form_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(form_frame, text="Name:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.trainer_name_entry = ttk.Entry(form_frame, width=30)
        self.trainer_name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Specialization:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        self.trainer_spec_entry = ttk.Entry(form_frame, width=30)
        self.trainer_spec_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(form_frame, text="Contact:").grid(row=0, column=2, padx=5, pady=5, sticky='w')
        self.trainer_contact_entry = ttk.Entry(form_frame, width=30)
        self.trainer_contact_entry.grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Button(form_frame, text="Add Trainer", command=self.add_trainer).grid(row=1, column=3, padx=5, pady=5)

        # --- List of trainers ---
        list_frame = ttk.LabelFrame(self.trainers_tab, text="Trainer List")
        list_frame.pack(fill='both', expand=True, padx=5, pady=5)

        cols = ('id', 'name', 'specialization', 'contact', 'member_count')
        self.trainer_tree = ttk.Treeview(list_frame, columns=cols, show='headings')
        for col in cols:
            self.trainer_tree.heading(col, text=col.replace('_', ' ').capitalize())
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.trainer_tree.yview)
        self.trainer_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.trainer_tree.pack(fill='both', expand=True)
        
        # --- Action buttons ---
        action_frame = ttk.Frame(self.trainers_tab)
        action_frame.pack(fill='x', padx=5, pady=5)
        ttk.Button(action_frame, text="Refresh List", command=self.refresh_trainer_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Delete Selected", command=self.delete_trainer).pack(side=tk.LEFT, padx=5)

    def refresh_trainer_list(self):
        """Gets all trainers."""
        try:
            for item in self.trainer_tree.get_children():
                self.trainer_tree.delete(item)
                
            trainer_names = ['None'] # For un-assigning
            with app.app_context():
                
                # --- THIS IS THE FIX ---
                # We added .unique() before .all() to handle the joined load
                query = db.select(Trainer).options(joinedload(Trainer.members))
                trainers = db.session.scalars(query).unique().all()
                # --- END OF FIX ---

                for trainer in trainers:
                    self.trainer_tree.insert('', tk.END, values=[
                        trainer.id, trainer.name, trainer.specialization,
                        trainer.contact, len(trainer.members)
                    ])
                    trainer_names.append(trainer.name)
            
            # Update the trainer assignment dropdown in the members tab
            self.trainer_assign_combo['values'] = trainer_names
            self.trainer_assign_combo.set('None')

        except Exception as e:
            messagebox.showerror("Error", f"Could not load trainers: {e}")

    def add_trainer(self):
        """Adds a new trainer."""
        name = self.trainer_name_entry.get()
        spec = self.trainer_spec_entry.get()
        contact = self.trainer_contact_entry.get()

        if not name:
            messagebox.showerror("Error", "Name is required")
            return

        try:
            with app.app_context():
                trainer = Trainer(
                    name=name, 
                    specialization=spec, 
                    contact=contact
                )
                db.session.add(trainer)
                db.session.commit()
            
            messagebox.showinfo("Success", f"Trainer {name} added.")
            self.trainer_name_entry.delete(0, tk.END)
            self.trainer_spec_entry.delete(0, tk.END)
            self.trainer_contact_entry.delete(0, tk.END)
            self.refresh_trainer_list()

        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_trainer(self):
        """Deletes a trainer."""
        try:
            selected_item = self.trainer_tree.focus()
            if not selected_item:
                messagebox.showwarning("No Selection", "Please select a trainer to delete.")
                return
            
            trainer_id = self.trainer_tree.item(selected_item)['values'][0]
            
            if not messagebox.askyesno("Confirm", "Are you sure? This will unassign the trainer from all members."):
                return

            with app.app_context():
                trainer = db.session.get(Trainer, trainer_id)
                if not trainer:
                    messagebox.showerror("Error", "Trainer not found")
                    return

                # Unassign members before deleting
                for member in trainer.members:
                    member.trainer_id = None
                
                db.session.delete(trainer)
                db.session.commit()
                
            messagebox.showinfo("Success", "Trainer deleted.")
            self.refresh_trainer_list()
            self.refresh_member_list() # Refresh members to show 'N/A'
            
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def assign_trainer(self):
        """Assigns a trainer to a member."""
        member_id = self.get_selected_member_id()
        if not member_id:
            return
            
        trainer_name = self.trainer_assign_combo.get()

        try:
            with app.app_context():
                member = db.session.get(Member, member_id)
                if not member:
                    messagebox.showerror("Error", "Member not found")
                    return
                
                if not trainer_name or trainer_name == 'None':
                    member.trainer_id = None
                    messagebox.showinfo("Success", f"Trainer unassigned from {member.name}.")
                else:
                    trainer = db.session.scalar(db.select(Trainer).filter_by(name=trainer_name))
                    if not trainer:
                        messagebox.showerror("Error", "Trainer not found")
                        return
                    member.trainer = trainer
                    messagebox.showinfo("Success", f"{trainer.name} assigned to {member.name}.")
                
                db.session.commit()
            
            self.refresh_member_list()
            self.refresh_trainer_list() # Refreshes member count
            
        except Exception as e:
            db.session.rollback()
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    # -------------------------------------------
    # 📜 REPORTS TAB
    # -------------------------------------------
    def create_reports_widgets(self):
        frame = ttk.LabelFrame(self.reports_tab, text="Generate Reports")
        frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(frame, text="Export ALL Members (.csv)", command=self.export_members_csv).pack(pady=10, fill='x', padx=20)
        ttk.Button(frame, text="Export ALL Payments (.csv)", command=self.export_payments_csv).pack(pady=10, fill='x', padx=20)

    def export_members_csv(self):
        """Generates a CSV export of all members."""
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save Members Report"
        )
        if not path:
            return

        try:
            with app.app_context():
                members = db.session.scalars(
                    db.select(Member).options(joinedload(Member.trainer))
                ).all()
                
                output = io.StringIO()
                writer = csv.writer(output)
                
                writer.writerow(['ID', 'Name', 'Email', 'Membership Type', 'Membership Expiry', 'Last Check-in', 'Current BMI', 'Trainer'])
                
                for member in members:
                    trainer_name = member.trainer.name if member.trainer else 'N/A'
                    writer.writerow([
                        member.id,
                        member.name,
                        member.email,
                        member.membership_type,
                        member.membership_expiry.isoformat() if member.membership_expiry else 'N/A',
                        member.last_check_in.isoformat() if member.last_check_in else 'N/A',
                        member.bmi if member.bmi else 'N/A',
                        trainer_name
                    ])
            
            # Write the in-memory file to the disk
            with open(path, 'w', newline='', encoding='utf-8') as f:
                f.write(output.getvalue())
            
            messagebox.showinfo("Success", f"Members report saved to {path}")

        except Exception as e:
            messagebox.showerror("Error", f"Error exporting members CSV: {e}")

    def export_payments_csv(self):
        """Generates a CSV export of all payments."""
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Save Payments Report"
        )
        if not path:
            return
            
        try:
            with app.app_context():
                payments = db.session.scalars(
                    db.select(Payment).options(joinedload(Payment.member))
                ).all()
                
                output = io.StringIO()
                writer = csv.writer(output)
                
                writer.writerow(['Payment ID', 'Member ID', 'Member Name', 'Amount', 'Payment Date', 'Next Due Date'])
                
                for payment in payments:
                    writer.writerow([
                        payment.id,
                        payment.member_id,
                        payment.member.name if payment.member else 'Unknown',
                        payment.amount,
                        payment.payment_date.isoformat(),
                        payment.next_due.isoformat() if payment.next_due else 'N/A'
                    ])
            
            with open(path, 'w', newline='', encoding='utf-8') as f:
                f.write(output.getvalue())

            messagebox.showinfo("Success", f"Payments report saved to {path}")

        except Exception as e:
            messagebox.showerror("Error", f"Error exporting payments CSV: {e}")


# -------------------------------------------
# INIT
# -------------------------------------------
if __name__ == '__main__':
    # We must be in the app context to create the tables
    with app.app_context():
        db.create_all()
    
    # Create and run the Tkinter application
    root = tk.Tk()
    app_gui = GymApp(root)
    root.mainloop()