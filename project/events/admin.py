import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import Event, Registration, ContactMessage
# Register your models here.
class ExportCsv:
    def export_as_csv(self, request, queryset):
        meta = self.model._meta
        field_names = [field.name for field in meta.fields]

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename={}.csv'.format(meta)
        writer = csv.writer(response)

        writer.writerow(field_names)
        for obj in queryset:
            writer.writerow([getattr(obj, field) for field in field_names])

        return response

    export_as_csv.short_description = "Export"


class AdminEvent(admin.ModelAdmin, ExportCsv):
    list_display = ["title", "short_description", "date", "location", "is_published", "capacity"]
    search_fields = ("title", "location")
    list_filter = ["date"]
    actions = ["export_as_csv"]


admin.site.register(Event, AdminEvent)


class AdminRegister(admin.ModelAdmin, ExportCsv):
    list_display = ["event", "name", "email", "created_at", "status"]
    readonly_fields = ["event", "name", "email", "phone", "comment", "created_at"]
    search_fields = ("name", "email")
    list_filter = ("event", "status")
    actions = ["export_as_csv"]

    def has_add_permission(self, request):
        return False


admin.site.register(Registration, AdminRegister)


class AdminContact(admin.ModelAdmin, ExportCsv):
    list_display = ["name", "email", "created_at"]
    readonly_fields = ["name", "email", "message", "created_at"]
    search_fields = ("name", "email")
    actions = ["export_as_csv"]

    def has_add_permission(self, request):
        return False

admin.site.register(ContactMessage, AdminContact)