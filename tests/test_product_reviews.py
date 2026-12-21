import unittest
from unittest.mock import patch

from werkzeug.datastructures import MultiDict

import database as db
from app import app


REVIEW_ERROR = "Select a rating from 1 to 5 stars and enter a review."


class ProductReviewTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["email"] = "shopper@example.com"
            session["login_status"] = True

        add_review_patcher = patch.object(db, "products_add_user_review")
        self.add_review = add_review_patcher.start()
        self.addCleanup(add_review_patcher.stop)

        product_patcher = patch.object(
            db,
            "retrieve_products_by_id",
            return_value={
                "ref": "static/img/products/hat.jpg",
                "name": "Cap",
                "description": "A cap",
                "price": 10,
            },
        )
        product_patcher.start()
        self.addCleanup(product_patcher.stop)

        ratings_patcher = patch.object(
            db, "get_ratings_reviews_by_id", return_value=(0, [[]])
        )
        ratings_patcher.start()
        self.addCleanup(ratings_patcher.stop)

    def post_review(self, data):
        return self.client.post("/view_product/1", data=data)

    def assert_invalid_review(self, data):
        response = self.post_review(data)

        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('id="review_error"', page)
        self.assertIn(REVIEW_ERROR, page)
        self.add_review.assert_not_called()

    def test_missing_rating_returns_validation_message(self):
        self.assert_invalid_review({"review_text_field": "Good cap"})

    def test_non_integer_rating_returns_validation_message(self):
        self.assert_invalid_review(
            {"rating": "invalid", "review_text_field": "Good cap"}
        )

    def test_out_of_range_rating_returns_validation_message(self):
        for rating in ("0", "6"):
            with self.subTest(rating=rating):
                self.assert_invalid_review(
                    {"rating": rating, "review_text_field": "Good cap"}
                )

    def test_blank_review_returns_validation_message(self):
        self.assert_invalid_review({"rating": "4", "review_text_field": "   "})

    def test_multiple_ratings_return_validation_message(self):
        self.assert_invalid_review(
            MultiDict(
                [("rating", "4"), ("rating", "5"), ("review_text_field", "Good cap")]
            )
        )

    def test_valid_review_is_saved(self):
        response = self.post_review({"rating": "5", "review_text_field": "Good cap"})

        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertNotIn('id="review_error"', page)
        self.assertIn('value="" required>', page)
        self.add_review.assert_called_once_with(
            "shopper@example.com", 1, 5, "Good cap"
        )

    def test_product_form_has_required_controls_and_a_valid_review_reference(self):
        response = self.client.get("/view_product/1")
        page = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(page.count('type="radio" name="rating"'), 5)
        self.assertEqual(page.count('name="rating" value='), 5)
        self.assertIn('id="review_text_field"', page)
        self.assertIn('required><br>', page)
        self.assertIn("getElementById('review_text_field')", page)
        self.assertNotIn("getElementById('text')", page)


if __name__ == "__main__":
    unittest.main()
