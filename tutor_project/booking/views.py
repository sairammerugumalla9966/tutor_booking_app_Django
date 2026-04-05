
# Create your views here.
from django.shortcuts import render, redirect
from .models import User
from django.contrib import messages

def home(request):
    return redirect('login')

def login_view(request):
    return render(request, 'login.html')


def register(request):
    if request.method == 'POST':
        name = request.POST['name']
        email = request.POST['email']
        password = request.POST['password']
        role = request.POST['role']

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists ❌")
            return redirect('register')

        User.objects.create(
            name=name,
            email=email,
            password=password,
            role=role
        )

        messages.success(request, "Registration successful ✅")
        return redirect('login')

    return render(request, 'register.html')


def login_view(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']

        user = User.objects.filter(email=email, password=password).first()

        if user:

            if user.role == 'tutor' and not user.is_approved:
                return render(request, 'login.html', {'error': 'Waiting for Admin Approval ⏳'})

            request.session['user_id'] = user.id
            request.session['role'] = user.role
            request.session['name'] = user.name

            return redirect('dashboard')

        else:
            return render(request, 'login.html', {'error': 'Invalid Credentials ❌'})

    return render(request, 'login.html')



def dashboard(request):
    if 'user_id' not in request.session:
        return redirect('login')

    role = request.session['role']

    if role == 'student':
        return render(request, 'student_dashboard.html')

    elif role == 'tutor':
        return render(request, 'tutor_dashboard.html')

    elif role == 'admin':
        return render(request, 'admin_dashboard.html')
    
# View all users
def view_users(request):
    if request.session.get('role') != 'admin':
        return redirect('login')

    users = User.objects.all()
    return render(request, 'view_users.html', {'users': users})


# View tutors (pending approval)
def view_tutors(request):
    if request.session.get('role') != 'admin':
        return redirect('login')

    tutors = User.objects.filter(role='tutor', is_approved=False)
    return render(request, 'approve_tutors.html', {'tutors': tutors})


# Approve tutor
def approve_tutor(request, user_id):
    if request.session.get('role') != 'admin':
        return redirect('login')

    user = User.objects.get(id=user_id)
    user.is_approved = True
    user.save()

    return redirect('view_tutors')

def delete_user(request, user_id):
    if request.session.get('role') != 'admin':
        return redirect('login')

    user = User.objects.get(id=user_id)
    user.delete()

    return redirect('view_users')

def all_slots_admin(request):
    if request.session.get('role') != 'admin':
        return redirect('login')

    slots = Slot.objects.all()
    return render(request, 'all_slots_admin.html', {'slots': slots})



def all_bookings(request):
    if request.session.get('role') != 'admin':
        return redirect('login')

    bookings = Booking.objects.all()
    return render(request, 'all_bookings.html', {'bookings': bookings})



def admin_cancel_booking(request, booking_id):
    if request.session.get('role') != 'admin':
        return redirect('login')

    booking = Booking.objects.get(id=booking_id)

    # Free the slot
    slot = booking.slot
    slot.is_booked = False
    slot.save()

    booking.delete()

    return redirect('all_bookings')



def reassign_booking(request, booking_id):
    if request.session.get('role') != 'admin':
        return redirect('login')

    booking = Booking.objects.get(id=booking_id)

    if request.method == 'POST':
        new_slot_id = request.POST.get('slot_id')
        new_slot = Slot.objects.get(id=new_slot_id)

        # 1. Free old slot
        old_slot = booking.slot
        old_slot.is_booked = False
        old_slot.save()

        # 2. Assign new slot
        booking.slot = new_slot
        booking.tutor = new_slot.tutor
        booking.save()

        # 3. Mark new slot as booked
        new_slot.is_booked = True
        new_slot.save()

        return redirect('all_bookings')

    # Show only available slots
    slots = Slot.objects.filter(is_booked=False)

    return render(request, 'reassign_booking.html', {
        'booking': booking,
        'slots': slots
    })



from .models import Slot

# Create Slot
def create_slot(request):
    if request.session.get('role') != 'tutor':
        return redirect('login')

    if request.method == 'POST':
        tutor_id = request.session.get('user_id')
        date = request.POST.get('date')
        time = request.POST.get('time')

        Slot.objects.create(
            tutor_id=tutor_id,
            date=date,
            time=time
        )

        return redirect('my_slots')

    return render(request, 'create_slot.html')


# View My Slots
def my_slots(request):
    if request.session.get('role') != 'tutor':
        return redirect('login')

    tutor_id = request.session.get('user_id')
    slots = Slot.objects.filter(tutor_id=tutor_id)

    return render(request, 'my_slots.html', {'slots': slots})


from .models import Booking

# View all slots (for students)
def all_slots(request):
    if request.session.get('role') != 'student':
        return redirect('login')

    slots = Slot.objects.filter(is_booked=False)
    return render(request, 'all_slots.html', {'slots': slots})


def book_slot(request, slot_id):
    if request.session.get('role') != 'student':
        return redirect('login')

    student_id = request.session.get('user_id')

    # Get objects
    student = User.objects.get(id=student_id)
    slot = Slot.objects.get(id=slot_id)
    tutor = User.objects.get(id=slot.tutor_id)

    # Prevent double booking (important)
    if slot.is_booked:
        return redirect('all_slots')

    # Create booking using objects (NOT IDs)
    Booking.objects.create(
        student=student,
        tutor=tutor,
        slot=slot,
        status='booked'
    )

    # Mark slot as booked
    slot.is_booked = True
    slot.save()

    return redirect('all_slots')


from .models import Booking, User, Slot

def my_bookings(request):
    role = request.session.get('role')
    user_id = request.session.get('user_id')

    if role == 'student':
        bookings = Booking.objects.filter(student_id=user_id)

    elif role == 'tutor':
        bookings = Booking.objects.filter(tutor_id=user_id)

    else:
        return redirect('login')

    return render(request, 'my_bookings.html', {'bookings': bookings})


def cancel_booking(request, booking_id):
    if request.session.get('role') != 'student':
        return redirect('login')

    booking = Booking.objects.get(id=booking_id)

    # Make slot available again
    slot = Slot.objects.get(id=booking.slot_id)
    slot.is_booked = False
    slot.save()

    # Delete booking
    booking.delete()

    return redirect('my_bookings')


