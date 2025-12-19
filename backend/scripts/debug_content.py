import os

# Define path
file_path = os.path.join(os.getcwd(), "app", "models", "schemas.py")

print(f"📂 TARGET FILE: {file_path}")

if os.path.exists(file_path):
    print("✅ File found. Dumping content below:\n" + "=" * 50)
    with open(file_path, "r", encoding="utf-8") as f:
        print(f.read())
    print("=" * 50 + "\nEnd of File")
else:
    print("❌ ERROR: File not found at this path.")
