from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.http import HttpResponse


@api_view(["GET"])
def download_template(request, type):

    templates = {

        "subjects": "name,department\n",

        "faculty": "name of faculty,college id,department,email id,dob\n",

        "students": "name,college_id,email,class_group,dob\n",

        "rooms": "room no.,capacity\n",

        "classes": "name,working_days,periods_per_day\n"
    }

    type = type.lower()

    if type not in templates:
        return Response({"error": "Invalid template type"}, status=400)

    response = HttpResponse(
        templates[type],
        content_type="text/csv"
    )

    response["Content-Disposition"] = f'attachment; filename="{type}_template.csv"'

    return response