const submitBtn = document.querySelector(".submit-btn"),
  password = document.querySelector("#password"),
  email = document.querySelector("#email"),
  errorDisplayers = document.getElementsByClassName("error"),
  inputFields = document.querySelectorAll("input"),
  cardContainer = document.querySelector(".card-container"),
  outroOverlay = document.querySelector(".outro-overlay");

let count = 2;

function onValidation(current, messageString, booleanTest) {
  if (!current) return; // Prevent error if 'current' is undefined
  current.textContent = messageString;
  booleanTest != 0 ? ++count : count;
}

for (let i = 0; i < inputFields.length; i++) {
  let currentInputField = inputFields[i];
  let currentErrorDisplayer = errorDisplayers[i];

  if (!currentErrorDisplayer) continue; // Skip if there is no matching error displayer

  currentInputField.addEventListener("keyup", (e) => {
    let message = currentErrorDisplayer;
    e.target.value !== ""
      ? onValidation(message, "", 0)
      : onValidation(message, "*This field is Required", 0);
  });
}

email.addEventListener("keyup", (e) => {
  let message = errorDisplayers[2];
  email.value.includes("@") & email.value.includes(".com")
    ? onValidation(message, "", 1)
    : onValidation(message, "*Please provide a valid Email", 0);
});

password.addEventListener("keyup", (e) => {
  let message = errorDisplayers[4];
  password.value.length >= 8
    ? onValidation(message, "", 1)
    : onValidation(message, "Password requires minimum 8 characters", 0);
});

// Success message functionality
const successMessage = document.createElement("div");
successMessage.id = "success-message";
successMessage.textContent = "✅ Account created successfully!";
document.body.appendChild(successMessage);

successMessage.style.position = "fixed";
successMessage.style.bottom = "20px";
successMessage.style.left = "50%";
successMessage.style.transform = "translateX(-50%)";
successMessage.style.backgroundColor = "#06aa5e";
successMessage.style.color = "white";
successMessage.style.padding = "10px 20px";
successMessage.style.borderRadius = "5px";
successMessage.style.fontSize = "16px";
successMessage.style.display = "none";
successMessage.style.transition = "opacity 0.5s ease-in-out";

// Prevent form from refreshing after submission
document.querySelector("form").addEventListener("submit", (e) => {
  e.preventDefault(); // Stop form from submitting

  let isValid = true;

  document.querySelectorAll("input").forEach((input, index) => {
    if (!input.value.trim()) {
      errorDisplayers[index].textContent = "*This field is Required";
      isValid = false;
    } else {
      errorDisplayers[index].textContent = "";
    }
  });

  // Validate email
  if (
    !(email.value.trim().includes("@") && email.value.trim().includes(".com"))
  ) {
    errorDisplayers[1].textContent = "*Please provide a valid Email";
    isValid = false;
  }

  // Validate password length
  if (password.value.trim().length < 8) {
    errorDisplayers[2].textContent = "Password requires minimum 8 characters";
    isValid = false;
  }

  // Validate role selection
  if (document.querySelector("#role").value === "") {
    alert("Please select a role.");
    isValid = false;
  }

  if (isValid) {
    successMessage.style.display = "block";
    successMessage.style.opacity = "1";

    // Hide message after 3 seconds
    setTimeout(() => {
      successMessage.style.opacity = "0";
      setTimeout(() => {
        successMessage.style.display = "none";
      }, 500);
    }, 3000);

    // DO NOT SUBMIT THE FORM TO PREVENT REFRESH
  }
});
window.onload = function () {
  document.querySelectorAll("input").forEach((input) => {
    input.value = ""; // Clears each input field forcefully
  });

  if (document.querySelector("#role")) {
    document.querySelector("#role").selectedIndex = 0; // Reset dropdown selection
  }

  setTimeout(() => {
    document.querySelectorAll("input").forEach((input) => {
      input.value = ""; // Double clear to prevent autofill persistence
    });
  }, 100);
};
