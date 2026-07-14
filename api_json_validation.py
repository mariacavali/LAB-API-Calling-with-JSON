import json
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError, field_validator

load_dotenv()

client = OpenAI()


# -----------------------------
# Product Input Model
# -----------------------------
class ProductRequest(BaseModel):
    name: str = Field(..., min_length=3)
    price: float = Field(..., gt=0)
    category: str
    description: str = Field(..., min_length=10)
    stock: int = Field(..., ge=0)
    brand: Optional[str] = None

    @field_validator("category")
    @classmethod
    def validate_category(cls, value):
        allowed = ["Clothing", "Shoes", "Accessories"]

        if value not in allowed:
            raise ValueError(f"Category must be one of {allowed}")

        return value


# -----------------------------
# AI Output Model
# -----------------------------
class ProductListing(BaseModel):
    title: str
    description: str
    features: list[str]
    keywords: list[str]


# -----------------------------
# Helpers
# -----------------------------
def load_json(filename):
    with open(filename, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)


# -----------------------------
# AI Generation
# -----------------------------
def generate_listing(product):

    prompt = f"""
Create an SEO product listing.

Product Name: {product.name}
Price: {product.price}
Category: {product.category}
Description: {product.description}
Brand: {product.brand}
Stock: {product.stock}

Return ONLY JSON.

{{
"title":"...",
"description":"...",
"features":["...","...","..."],
"keywords":["...","...","..."]
}}
"""

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt,
    )

    text = response.output_text

    start = text.find("{")
    end = text.rfind("}") + 1

    listing = json.loads(text[start:end])

    return ProductListing(**listing)


# -----------------------------
# Single Request
# -----------------------------
def process_product(data):

    try:

        product = ProductRequest(**data)

        listing = generate_listing(product)

        return {
            "success": True,
            "product": product.name,
            "listing": listing.model_dump()
        }

    except ValidationError as e:

        return {
            "success": False,
            "product": data.get("name", ""),
            "errors": [
                {
                    "field": ".".join(str(x) for x in err["loc"]),
                    "message": err["msg"]
                }
                for err in e.errors()
            ]
        }

    except Exception as e:

        return {
            "success": False,
            "product": data.get("name", ""),
            "errors": [str(e)]
        }


# -----------------------------
# Main
# -----------------------------
print("\nVALID PRODUCT")
print("-" * 40)

valid = load_json("valid_product.json")

print(json.dumps(process_product(valid), indent=2))

print("\nINVALID PRODUCT")
print("-" * 40)

invalid = load_json("invalid_product.json")

print(json.dumps(process_product(invalid), indent=2))

print("\nBATCH PROCESSING")
print("-" * 40)

batch = load_json("batch_requests.json")

results = []

for item in batch:

    results.append(process_product(item))

save_json("batch_results.json", results)

print("Finished!")

print("Created batch_results.json")