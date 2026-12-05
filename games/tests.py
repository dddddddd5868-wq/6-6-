from decimal import Decimal

from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Game


class GameRatingFilterTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.games = [
            Game.objects.create(
                title="Galaxy Quest", genre=Game.Genre.ACTION, rating=Decimal("8.5")
            ),
            Game.objects.create(
                title="Galaxy Tactics", genre=Game.Genre.STRATEGY, rating=Decimal("9.0")
            ),
            Game.objects.create(
                title="Cozy Farm", genre=Game.Genre.STRATEGY, rating=Decimal("6.5")
            ),
            Game.objects.create(
                title="Zero Hour", genre=Game.Genre.ACTION, rating=Decimal("0.0")
            ),
            Game.objects.create(
                title="Perfect Score", genre=Game.Genre.RPG, rating=Decimal("10.0")
            ),
        ]

    def setUp(self):
        cache.clear()

    def get_game_ids(self, response):
        return {game["id"] for game in response.data["results"]}

    def test_filters_by_minimum_rating_only(self):
        response = self.client.get(reverse("game-list"), {"min_rating": "8"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_game_ids(response),
            {self.games[0].id, self.games[1].id, self.games[4].id},
        )

    def test_filters_by_maximum_rating_only(self):
        response = self.client.get(reverse("game-list"), {"max_rating": "8.5"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.get_game_ids(response),
            {self.games[0].id, self.games[2].id, self.games[3].id},
        )

    def test_filters_by_minimum_and_maximum_rating(self):
        response = self.client.get(
            reverse("game-list"),
            {"min_rating": "7", "max_rating": "9.5"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.get_game_ids(response), {self.games[0].id, self.games[1].id})

    def test_rejects_minimum_rating_greater_than_maximum(self):
        response = self.client.get(
            reverse("game-list"),
            {"min_rating": "9.5", "max_rating": "9"},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("min_rating", response.data)
        self.assertEqual(
            str(response.data["min_rating"]),
            "Минимальный рейтинг не может быть больше максимального.",
        )

    def test_rejects_non_numeric_rating(self):
        response = self.client.get(reverse("game-list"), {"min_rating": "abc"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("min_rating", response.data)
        self.assertEqual(str(response.data["min_rating"]), "Укажите число от 0 до 10.")

    def test_rejects_rating_outside_zero_to_ten(self):
        for parameter, value in (("min_rating", "11"), ("max_rating", "-1")):
            with self.subTest(parameter=parameter, value=value):
                response = self.client.get(reverse("game-list"), {parameter: value})

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(parameter, response.data)
                self.assertEqual(
                    str(response.data[parameter]),
                    "Рейтинг должен быть от 0 до 10.",
                )

    def test_rejects_nan_and_infinite_ratings(self):
        for parameter, value in (("min_rating", "nan"), ("max_rating", "inf")):
            with self.subTest(parameter=parameter, value=value):
                response = self.client.get(reverse("game-list"), {parameter: value})

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(parameter, response.data)
                self.assertEqual(
                    str(response.data[parameter]),
                    "Рейтинг должен быть от 0 до 10.",
                )

    def test_rating_filter_works_with_title_search_and_genre_filter(self):
        response = self.client.get(
            reverse("game-list"),
            {
                "search": "Galaxy",
                "genre": Game.Genre.STRATEGY,
                "min_rating": "8.5",
                "max_rating": "9.5",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.get_game_ids(response), {self.games[1].id})

    def test_without_filters_returns_all_games(self):
        response = self.client.get(reverse("game-list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.get_game_ids(response), {game.id for game in self.games})