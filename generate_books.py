
import csv
import random

random.seed(42)

topics = {
    "Python Programming": [
        "Python Fundamentals", "Advanced Python", "Python Projects",
        "Python for Beginners", "Python Automation", "Python Testing",
        "Python Data Processing", "Python GUI Development"
    ],
    "Java Programming": [
        "Java Fundamentals", "Advanced Java", "Java OOP",
        "Java Collections", "Java Multithreading", "Java Projects"
    ],
    "Web Development": [
        "HTML Fundamentals", "CSS Design", "JavaScript Development",
        "Frontend Engineering", "Backend Development", "Full Stack Development"
    ],
    "Artificial Intelligence": [
        "AI Fundamentals", "Generative AI", "AI Applications",
        "Natural Language Processing", "Computer Vision", "AI Ethics"
    ],
    "Machine Learning": [
        "Machine Learning Basics", "Deep Learning", "Neural Networks",
        "Supervised Learning", "Unsupervised Learning", "Reinforcement Learning"
    ],
    "Database": [
        "SQL Fundamentals", "Database Design", "MySQL Development",
        "PostgreSQL", "MongoDB", "Database Administration"
    ],
    "Computer Science": [
        "Computer Fundamentals", "Computer Architecture",
        "Operating Systems", "Compiler Design", "Theory of Computation"
    ],
    "Data Structures": [
        "Arrays and Strings", "Linked Lists", "Trees and Graphs",
        "Searching Algorithms", "Sorting Algorithms", "Dynamic Programming"
    ],
    "Cybersecurity": [
        "Cybersecurity Basics", "Network Security", "Ethical Security Concepts",
        "Digital Forensics", "Cryptography", "Information Security"
    ],
    "Networking": [
        "Computer Networks", "Network Protocols", "Wireless Networks",
        "Cloud Networking", "Network Administration"
    ],
    "Cloud Computing": [
        "Cloud Fundamentals", "AWS Concepts", "Azure Fundamentals",
        "Google Cloud", "Cloud Architecture", "DevOps Fundamentals"
    ],
    "Mathematics": [
        "Discrete Mathematics", "Linear Algebra", "Calculus",
        "Probability", "Statistics", "Numerical Methods"
    ],
    "Electronics": [
        "Digital Electronics", "Analog Circuits", "Microprocessors",
        "Microcontrollers", "Embedded Systems"
    ],
    "Physics": [
        "Classical Physics", "Modern Physics", "Quantum Physics",
        "Thermodynamics", "Electromagnetism"
    ],
    "Chemistry": [
        "Organic Chemistry", "Inorganic Chemistry",
        "Physical Chemistry", "Analytical Chemistry"
    ],
    "Business": [
        "Business Management", "Entrepreneurship", "Marketing",
        "Financial Management", "Business Communication"
    ],
    "Communication Skills": [
        "English Communication", "Professional Writing",
        "Public Speaking", "Interview Preparation"
    ],
    "Environmental Science": [
        "Environmental Studies", "Climate Science",
        "Renewable Energy", "Sustainable Development"
    ],
}

formats = [
    "Complete Guide",
    "Fundamentals",
    "Practical Handbook",
    "Advanced Concepts",
    "Learning Workbook",
    "Project Guide",
    "Study Manual",
    "Modern Applications",
    "Essential Techniques",
    "Comprehensive Reference"
]

levels = [
    "Beginner",
    "Intermediate",
    "Advanced"
]

authors = [
    "Alex Morgan", "James Wilson", "Robert Taylor",
    "David Anderson", "Michael Thomas", "Daniel Martin",
    "John Walker", "William Clark", "Thomas Lewis",
    "Richard Hall", "Peter Young", "Steven King"
]

books = []
used_titles = set()

for category, subject_list in topics.items():
    for subject in subject_list:
        for level in levels:
            for book_format in formats:
                title = f"{subject}: {level} {book_format}"

                if title not in used_titles:
                    used_titles.add(title)

                    books.append({
                        "title": title,
                        "author": random.choice(authors),
                        "category": category
                    })

# Generate additional unique titles if needed
while len(books) < 3000:
    category = random.choice(list(topics.keys()))
    subject = random.choice(topics[category])
    level = random.choice(levels)
    book_format = random.choice(formats)

    title = (
        f"{subject}: {level} {book_format} "
        f"Volume {len(books) + 1}"
    )

    if title not in used_titles:
        used_titles.add(title)

        books.append({
            "title": title,
            "author": random.choice(authors),
            "category": category
        })

books = books[:3000]

with open("books_3000.csv", "w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=["title", "author", "category", "isbn", "quantity"]
    )

    writer.writeheader()

    for i, book in enumerate(books, start=1):
        writer.writerow({
            "title": book["title"],
            "author": book["author"],
            "category": book["category"],
            "isbn": f"9790000{i:06d}",
            "quantity": 5
        })

print("================================")
print("3000 BOOKS CSV CREATED!")
print("Total Books:", len(books))
print("Unique Titles:", len(used_titles))
print("Unique ISBN:", len(set(f'9790000{i:06d}' for i in range(1, 3001))))
print("================================")
