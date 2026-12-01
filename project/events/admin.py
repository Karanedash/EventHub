from django.contrib import admin
from .models import Event, Registration, ContactMessage
# Register your models here.
class AdminEvent(admin.ModelAdmin):
    list_display = ["title", "short_description", "date", "location", "is_published", "capacity"]
    search_fields = ("title", "location")
    list_filter = ["date"]


admin.site.register(Event, AdminEvent)


class AdminRegister(admin.ModelAdmin):
    list_display = ["event", "name", "email", "created_at", "status"]
    readonly_fields = ["event", "name", "email", "phone", "comment", "created_at", "status"]
    search_fields = ("name", "email")

    def has_add_permission(self, request):
        return False


admin.site.register(Registration, AdminRegister)


class AdminContact(admin.ModelAdmin):
    list_display = ["name", "email", "created_at"]
    readonly_fields = ["name", "email", "message", "created_at"]
    search_fields = ("name", "email")

    def has_add_permission(self, request):
        return False

admin.site.register(ContactMessage, AdminContact)