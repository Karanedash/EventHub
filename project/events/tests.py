import time
from datetime import timedelta
import smtplib
from django.core import mail
from django.core.signing import TimestampSigner
from unittest.mock import patch
from .forms import RegistrationForm, ContactForm
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Event, Registration, ContactMessage


def make_event(title="Тест", published=True, days=1):
    return Event.objects.create(
        title=title,
        short_description="Краткое",
        description="Описание",
        date=timezone.now() + timedelta(days=1),
        location="Место",
        capacity=10,
        is_published=published,
    )


class EventModelTest(TestCase):
    # проверка сообщения на главной странице при отсутствии мероприятий
    def test_no_events_main(self):
        response = self.client.get(reverse("main"))
        self.assertTemplateUsed(response, "events/home.html")
        self.assertContains(response, "Пока нет мероприятий")


    # проверка создания списка из 3 ближайших мероприятий на главной странице
    def test_published_events_main(self):
        for i in range(5):
            make_event(f"Event {i}", days=i+1)
        response = self.client.get(reverse("main"))
        self.assertEqual(len(response.context["latest_event_list"]), 3)
        self.assertNotContains(response, "Пока нет мероприятий")


    # проверяет, что неопубликованные мероприятия не попадут в видимый список на главной странице
    def test_not_published_events_main(self):
        make_event("not published", published=False)
        response = self.client.get(reverse("main"))
        not_published_events = [event.title for event in response.context["latest_event_list"]]
        self.assertNotIn("not published", not_published_events)


    # проверка сообщение на странице доступных мероприятий при их отсутствии
    def test_no_events_event_list(self):
        response = self.client.get(reverse("event_list"))
        self.assertTemplateUsed(response, "events/event_list.html")
        self.assertContains(response, "Пока нет мероприятий")


    # проверка создания списка всех доступных мероприятий
    def test_published_events_event_list(self):
        make_event("published")
        response = self.client.get(reverse("event_list"))
        published_events = [event.title for event in response.context["page_obj"]]
        self.assertIn("published", published_events)


    # проверяет, что неопубликованные мероприятия не попадут в видимый список на странице доступных мероприятий
    def test_not_published_events_event_list(self):
        make_event("not published", published=False)
        response = self.client.get(reverse("event_list"))
        not_published_events = [event.title for event in response.context["page_obj"]]
        self.assertNotIn("not published", not_published_events)


    # проверка пагинации
    def test_pagination_event_list(self):
        for i in range(7):
            make_event(f"Event {i}", days=i+1)
        first_page = self.client.get(reverse("event_list"))
        second_page = self.client.get(reverse("event_list") + "?page=2")
        self.assertEqual(len(first_page.context["page_obj"]), 6)
        self.assertEqual(len(second_page.context["page_obj"]), 1)


    # проверка создания страницы с подробностями мероприятия
    def test_published_details(self):
        event = make_event()
        response = self.client.get(reverse("details", args=[event.id]))
        self.assertTemplateUsed(response, "events/details.html")
        self.assertEqual(response.status_code, 200)


    # проверка 404 при открытии страницы подробностей неопубликованного мероприятия
    def test_not_published_details(self):
        event = make_event(published=False)
        response = self.client.get(reverse("details", args=[event.id]))
        self.assertEqual(response.status_code, 404)


    # проверка 404 при открытии страницы подробностей несуществующего мероприятия
    def test_not_existing_details(self):
        response = self.client.get(reverse("details", args=[100000]))
        self.assertEqual(response.status_code, 404)



class RegistrationModelTest(TestCase):
    def setUp(self):
        self.event = make_event(title="test")
        self.details_url = reverse("details", kwargs={"event_id": self.event.id})
        self.reg_url = reverse("reg" , kwargs={"event_id": self.event.id})
        self.valid_data = {
            "name": "max",
            "email": "max@example.com",
            "phone": "+79991234567",
            "comment": "test",
        }


    # проверка открытия формы
    def test_registration_form_open(self):
        response = self.client.get(self.details_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "events/details.html")
        self.assertIsInstance(response.context["form"], RegistrationForm)


    # проверка успешной отправки формы
    def test_registration_form_success(self):
        response = self.client.post(self.reg_url, data=self.valid_data)
        self.assertRedirects(response, self.details_url)
        self.assertEqual(Registration.objects.count(), 1)

        form_variant = Registration.objects.first()
        self.assertEqual(form_variant.name, "max")
        self.assertEqual(form_variant.email, "max@example.com")
        self.assertEqual(form_variant.event, self.event)


    # проверка ошибки отправки формы
    def test_registration_form_fail(self):
        data = {**self.valid_data, "name": "123", "email": "email", "phone": "+7999dsdsd567", "comment": ""}
        response = self.client.post(self.reg_url, data=data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(Registration.objects.exists())


    # проверка пустой формы
    def test_registration_form_empty(self):
        data = {**self.valid_data, "name": "", "email": ""}
        response = self.client.post(self.reg_url, data=data)

        self.assertEqual(response.status_code, 200)
        form_variant = response.context["form"]
        self.assertFalse(form_variant.is_valid())
        self.assertEqual(set(form_variant.errors.keys()), {"name", "email"})
        self.assertFalse(Registration.objects.exists())


    # проверка валидации поля имени
    def test_name_field_validation(self):
        data = {**self.valid_data, "name": "123"}
        response = self.client.post(self.reg_url, data=data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)
        form_variant = response.context["form"]
        self.assertFormError(form_variant, "name", "Имя должно состоять только из букв!")
        self.assertFalse(Registration.objects.exists())


    # проверка валидации поля телефона
    def test_phone_field_validation(self):
        event = make_event(title="test")
        invalid_phones = [
            "+7999abcd123",
            "+799912345",
            "+19991234567",
        ]

        for bad_phone in invalid_phones:
            with self.subTest(phone=bad_phone):
                data = {**self.valid_data, "phone": bad_phone}
                response = self.client.post(self.reg_url, data=data)

                self.assertEqual(response.status_code, 200)
                self.assertIn("form", response.context)
                form_variant = response.context["form"]
                self.assertFormError(form_variant, "phone", "Введите корректный номер телефона!")

        self.assertFalse(Registration.objects.exists())


    # проверка учёта регистра email
    def test_email_register(self):
        data = {**self.valid_data, "email": "MAX@example.com"}
        self.client.post(self.reg_url, data=data)

        form_variant = Registration.objects.first()
        self.assertEqual(form_variant.email, "max@example.com")


    # проверка дубликата email
    def test_duplicate_registration(self):
        response1 = self.client.post(self.reg_url, data=self.valid_data)
        self.assertEqual(response1.status_code, 302)
        self.assertEqual(Registration.objects.count(), 1)

        response2 = self.client.post(self.reg_url, data=self.valid_data)
        self.assertEqual(response2.status_code, 200)
        self.assertIn("form", response2.context)
        self.assertFormError(response2.context["form"],"email","Такой email уже записан на мероприятие")
        self.assertEqual(Registration.objects.count(), 1)


    # проверка контроля вместимости
    def test_event_capacity(self):
        self.event.capacity = 1
        self.event.save()

        response1 = self.client.post(self.reg_url, data=self.valid_data)
        self.assertEqual(response1.status_code, 302)
        self.assertEqual(Registration.objects.count(), 1)

        data = {**self.valid_data, "email":"exm@example.com"}
        response2 = self.client.post(self.reg_url, data=data)
        self.assertContains(response2, "На мероприятии не осталось мест :(")
        self.assertEqual(Registration.objects.count(), 1)



class EmailTests(TestCase):
    def setUp(self):
        self.event = make_event(title="test")
        self.reg_url = reverse("reg" , kwargs={"event_id": self.event.id})
        self.valid_data = {
            "name": "max",
            "email": "max@example.com",
            "phone": "+79991234567",
            "comment": "test",
        }
        self.signer = TimestampSigner()
        self.reg = Registration.objects.create(event=self.event, **self.valid_data)
        self.token = self.signer.sign(self.reg.id)
        self.confirm_url = reverse("confirm", kwargs={"token": self.token})


    # проверка отправки письма
    def test_send_mail_success(self):
        data = {**self.valid_data, "email": "another@example.com"}
        self.client.post(self.reg_url, data=data)
        new_reg = Registration.objects.exclude(id=self.reg.id).get(event_id=self.event.id)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["another@example.com"])
        self.assertIn("max", email.body)

        token = email.body.split("/confirm/")[1].split("/")[0]
        self.assertEqual(self.signer.unsign(token), str(new_reg.id))


    # проверка ошибки отправки письма
    @patch("events.views.send_mail")
    def test_send_mail_failed(self, mock_send_mail):
        mock_send_mail.side_effect = smtplib.SMTPException("SMTP connection error")
        data = {**self.valid_data, "email": "another@example.com"}
        response = self.client.post(self.reg_url, data=data)

        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Registration.objects.count(), 1)


    # проверка подтверждения регистрации через письмо
    def test_email_confirm_success(self):
        response = self.client.get(self.confirm_url)
        self.assertEqual(response.status_code, 302)
        self.reg.refresh_from_db()
        self.assertTrue(self.reg.status == "confirmed")


    # проверка отклонения регистрации при истёкшем токене
    def test_email_confirm_time_out(self):
        past_time = time.time() - (72 * 60 * 60)
        with patch("time.time", return_value=past_time):
            expired_token = self.signer.sign(self.reg.id)

        expired_url = reverse("confirm", kwargs={"token": expired_token})
        response = self.client.get(expired_url)

        self.assertEqual(response.status_code, 302)
        self.reg.refresh_from_db()
        self.assertTrue(self.reg.status == "cancelled")


    # проверка сообщения при повторном подтверждении
    def test_email_confirm_already_done(self):
        self.reg.status = "confirmed"
        self.reg.save()
        response = self.client.get(self.confirm_url, follow=True)
        self.assertContains(response, "Заявка уже принята.")


    # проверка сломанного токена
    def test_email_broken_token(self):
        broken_url = reverse("confirm", kwargs={"token": "hsjsdkskjd"})
        response = self.client.get(broken_url)

        self.assertEqual(response.status_code, 302)
        self.reg.refresh_from_db()
        self.assertNotEqual(self.reg.status, "confirmed")



class ContactMessageModelTest(TestCase):
    def setUp(self):
        self.contacts_url = reverse("contacts")
        self.valid_data = {
            "name": "max",
            "email": "max@example.com",
            "message": "test",
        }


    # проверка открытия формы
    def test_contact_form_open(self):
        response = self.client.get(self.contacts_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "events/contacts.html")
        self.assertIsInstance(response.context["form"], ContactForm)


    # проверка успешной отправки формы
    def test_contact_form_success(self):
        response = self.client.post(self.contacts_url, data=self.valid_data)
        self.assertRedirects(response, reverse("contacts"))
        self.assertEqual(ContactMessage.objects.count(), 1)

        form_variant = ContactMessage.objects.first()
        self.assertEqual(form_variant.name, "max")
        self.assertEqual(form_variant.email, "max@example.com")
        self.assertEqual(form_variant.message, "test")


    # проверка ошибки отправки формы
    def test_contact_form_fail(self):
        data = {**self.valid_data, "name": "123", "email": "max", "message": ""}
        response = self.client.post(self.contacts_url, data=data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(ContactMessage.objects.exists())


    # проверка пустой формы
    def test_contact_form_empty(self):
        data = {**self.valid_data, "name": "", "email": "", "message": ""}
        response = self.client.post(self.contacts_url, data=data)

        self.assertEqual(response.status_code, 200)
        form_variant = response.context["form"]
        self.assertFalse(form_variant.is_valid())
        self.assertEqual(set(form_variant.errors.keys()), {"name", "email", "message"})
        self.assertFalse(ContactMessage.objects.exists())


    # проверка валидации поля имени
    def test_name_field_validation(self):
        data = {**self.valid_data, "name": "123"}
        response = self.client.post(self.contacts_url, data=data)

        self.assertEqual(response.status_code, 200)
        self.assertIn("form", response.context)
        form_variant = response.context["form"]
        self.assertFormError(form_variant, "name", "Имя должно состоять только из букв!")
        self.assertFalse(ContactMessage.objects.exists())


    # проверка учёта регистра email
    def test_email_register(self):
        data = {**self.valid_data, "email": "MAX@example.com"}
        self.client.post(self.contacts_url, data=data)
        form_variant = ContactMessage.objects.first()
        self.assertEqual(form_variant.email, "max@example.com")
