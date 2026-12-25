
document.addEventListener("DOMContentLoaded", function () {

    // NAVIGATION ACTIVE LINK
    const currentPage = window.location.pathname;

    document.querySelectorAll(".navbar nav a").forEach(function (link) {
        if (link.getAttribute("href") === currentPage) {
            link.classList.add("active");
        }
    });

    // SMOOTH SCROLL
    document.querySelectorAll('a[href^="#"]').forEach(function (link) {
        link.addEventListener("click", function (event) {
            const target = document.querySelector(this.getAttribute("href"));

            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth"
                });
            }
        });
    });

    // FEATURE CARD ANIMATION
    const cards = document.querySelectorAll(".feature-card");

    cards.forEach(function (card, index) {
        card.style.animation = `fadeIn 0.5s ease ${index * 0.15}s both`;
    });

    // CURRENT YEAR
    const footer = document.querySelector("footer p");

    if (footer) {
        footer.innerHTML = `© ${new Date().getFullYear()} CloudLibrary Management System | Built with Flask`;
    }

    console.log("Cloud Library JavaScript Loaded Successfully!");

});

document.addEventListener("DOMContentLoaded", function () {

    // Student form validation
    const studentForm = document.querySelector(
        'form[action*="add_student"]'
    );

    if (studentForm) {
        studentForm.addEventListener("submit", function (event) {

            const name = studentForm.querySelector(
                'input[name="name"]'
            ).value.trim();

            const email = studentForm.querySelector(
                'input[name="email"]'
            ).value.trim();

            const department = studentForm.querySelector(
                'select[name="department"]'
            ).value;

            if (!name || !email || !department) {
                event.preventDefault();
                alert("Please fill in all student details.");
                return;
            }

            if (!email.includes("@") || !email.includes(".")) {
                event.preventDefault();
                alert("Please enter a valid email address.");
            }

        });
    }

});
