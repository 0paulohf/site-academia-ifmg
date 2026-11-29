"use strict";

const studentForm = document.querySelector("#student-form");
const submitButton = document.querySelector("#register-student");

if (studentForm && submitButton) {
    studentForm.addEventListener("submit", () => {
        submitButton.disabled = true;
        submitButton.textContent = "Cadastrando...";
    });
}
