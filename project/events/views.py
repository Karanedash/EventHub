from django.conf import settings
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.generic import ListView
from django.core.signing import Signer, SignatureExpired, BadSignature
from django.core.signing import TimestampSigner
from .forms import RegistrationForm, ContactForm
from django.shortcuts import get_object_or_404, render, redirect
from .models import Event, Registration
from django.contrib import messages
from django.core.mail import send_mail
from django.urls import reverse
import smtplib
# Create your views here.


def main(request):
    latest_event_list = Event.objects.filter(is_published=True, date__gte=timezone.now()).order_by("date")[:3]
    context = {"latest_event_list": latest_event_list}
    return render(request, "events/home.html", context)


def event_list(request):
    events_list = Event.objects.filter(is_published=True, date__gte=timezone.now()).order_by("date")
    paginator = Paginator(events_list, 6)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    context = {"events_list": events_list, "page_obj": page_obj}
    return render(request, "events/event_list.html", context)


def details(request, event_id):
    event = get_object_or_404(Event, pk=event_id, is_published=True, date__gte=timezone.now())
    return render(request, "events/details.html", {"event": event, "form": RegistrationForm()})


def reg(request, event_id):
    event = get_object_or_404(Event, pk=event_id, is_published=True)

    if request.method != "POST":
        return redirect("details", event_id=event.id)

    count = Registration.objects.filter(event=event).exclude(status="cancelled").count()
    form = RegistrationForm(request.POST)

    if event.capacity is not None and count >= event.capacity:
        messages.error(request, "На мероприятии не осталось мест :(")

    elif form.is_valid():
        email = form.cleaned_data["email"]
        if Registration.objects.filter(email=email, event=event).exclude(status="cancelled").exists():
            form.add_error("email", "Такой email уже записан на мероприятие")
        else:
            registration = form.save(commit=False)
            registration.event = event
            registration.email = email
            registration.status = "new"
            registration.save()

            if mail(request, registration):
                messages.info(request,"Ваша заявка принята! На вашу почту отправлено письмо, подтвердите регистрацию, перейдя по ссылке.")
            else:
                registration.delete()
                messages.error(request, "Ошибка отправки письма.")

            return redirect("details", event_id=event.id)

    data = {"form": form, "event": event}
    return render(request, "events/details.html", data)


def mail(request, registration):
    signer = TimestampSigner()
    token = signer.sign(registration.id)
    confirm_url = request.build_absolute_uri(reverse("confirm", args=[token]))

    subject = "Подтвердите регистрацию на мероприятие."
    message = (
        f"Здравствуйте, {registration.name}! Вы записались на мероприятие "
        f"{registration.event.title} ({registration.event.date:%d.%m.%Y %H:%M})."
        f"Перейдите по ссылке, чтобы подтвердить регистрацию {confirm_url}"
    )
    from_email = settings.EMAIL_HOST_USER
    to_email = registration.email
    try:
        send_mail(subject, message, from_email, [to_email], fail_silently=False,)
        return True

    except (smtplib.SMTPException, ConnectionError, TimeoutError):
        return False


def confirm(request, token):
    signer = TimestampSigner()

    try:
        reg_id = signer.unsign(token, max_age=86400)
        registration = get_object_or_404(Registration, pk=reg_id)
        if registration.status == "new":
            registration.status = "confirmed"
            registration.save()
            messages.success(request, "Вы успешно зарегистрировались!")
        else:
            messages.info(request, "Заявка уже принята.")
        return redirect("details", event_id=registration.event.id)

    except SignatureExpired:
        reg_id = signer.unsign(token)
        registration = get_object_or_404(Registration, pk=reg_id)
        if registration.status == "new":
            registration.status = "cancelled"
            registration.save()
        messages.error(request, "Срок действия ссылки истёк.")
        return redirect("details", event_id=registration.event.id)

    except BadSignature:
        messages.error(request, "Некорректная ссылка подтверждения.")
        return redirect("main")


def about(request):
    return render(request, "events/about.html")


def contacts(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Сообщение успешно отправлено!")
            return redirect("contacts")
    else:
        form = ContactForm()

    return render(request, "events/contacts.html", {"form": form})