from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods

from operations.models import BusinessFile
from operations.ai_service import (
    ask_gemini,
    build_business_context,
)


@login_required
@require_http_methods(["GET", "POST"])
def ai_assistant(request):

    answer = None
    question = ""
    error = None
    selected_file_id = ""

    files = BusinessFile.objects.filter(
        user=request.user
    ).order_by("-uploaded_at")

    if request.method == "POST":

        question = request.POST.get(
            "question", ""
        ).strip()

        selected_file_id = request.POST.get(
            "dataset_id", ""
        )

        if not question:
            error = "Please enter a question."

        elif len(question) > 2000:
            error = "Please keep your question under 2000 characters."

        elif not selected_file_id:
            error = "Please select a business CSV file."

        else:

            business_file = get_object_or_404(
                BusinessFile,
                id=selected_file_id,
                user=request.user
            )

            try:

                context = build_business_context(
                    business_file.file,
                    question
                )

                answer = ask_gemini(
                    question,
                    context
                )

                if answer.startswith("Gemini API Error:"):
                    error = answer
                    answer = None

            except ValueError as exception:
                error = str(exception)

            except Exception as exception:
                error = f"Unable to process your dataset: {exception}"

    return render(
        request,
        "operations/ai_assistant.html",
        {
            "answer": answer,
            "question": question,
            "error": error,
            "files": files,
            "selected_file_id": selected_file_id,
        }
    )