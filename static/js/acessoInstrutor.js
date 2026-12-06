"use strict";

const instructorList = document.querySelector("#instructor-list");
const instructorSearch = document.querySelector("#instructor-search");
const searchStatus = document.querySelector("#instructor-search-status");
const instructorItems = instructorList
    ? [...instructorList.querySelectorAll("[data-instructor]")]
    : [];
const noSearchResults = document.querySelector("#no-instructor-search-results");

function normalize(value) {
    return value
        .trim()
        .toLocaleLowerCase("pt-BR")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "");
}

if (instructorSearch && searchStatus && instructorItems.length > 0) {
    const filterInstructors = () => {
        const query = normalize(instructorSearch.value);
        let visibleCount = 0;

        for (const instructor of instructorItems) {
            const matches = normalize(instructor.dataset.search).includes(query);
            instructor.hidden = !matches;
            if (matches) {
                visibleCount += 1;
            }
        }

        if (noSearchResults) {
            noSearchResults.hidden = visibleCount > 0;
        }

        searchStatus.textContent = query
            ? visibleCount === 0
                ? "Nenhum instrutor corresponde à busca."
                : `${visibleCount} ${visibleCount === 1 ? "instrutor encontrado" : "instrutores encontrados"}.`
            : `${instructorItems.length} ${instructorItems.length === 1 ? "instrutor cadastrado" : "instrutores cadastrados"}.`;
    };

    filterInstructors();
    instructorSearch.addEventListener("input", filterInstructors);
}
