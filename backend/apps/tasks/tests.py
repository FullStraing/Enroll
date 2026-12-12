from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient

from apps.analytics.models import ProductEvent
from apps.universities.models import University, Application, StudentUniversity


class TaskTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student",
            email="student@example.com",
            password="password123",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_generate_tasks_for_application(self):
        university = University.objects.create(name="Test University")
        StudentUniversity.objects.create(student=self.user, university=university)
        application = Application.objects.create(
            student=self.user,
            university=university,
            status="planned",
        )

        response = self.client.post(
            reverse("tasks_generate"),
            {"application_id": application.id},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(len(response.data) > 0)

    def test_first_task_created_event_records_once(self):
        first = self.client.post(
            reverse("tasks_list_create"),
            {
                "title": "Finish essay draft",
                "status": "planned",
                "priority": "medium",
            },
            format="json",
        )
        second = self.client.post(
            reverse("tasks_list_create"),
            {
                "title": "Prepare recommendation request",
                "status": "planned",
                "priority": "medium",
            },
            format="json",
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(ProductEvent.objects.filter(user=self.user, name="first_task_created").count(), 1)

    def test_cannot_attach_task_to_another_users_application(self):
        other_user = User.objects.create_user(username="other", password="test-password-123")
        university = University.objects.create(name="Other University")
        other_application = Application.objects.create(
            student=other_user,
            university=university,
            status="planned",
        )

        response = self.client.post(
            reverse("tasks_list_create"),
            {"title": "Sneaky task", "application_id": other_application.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("application_id", response.data)
