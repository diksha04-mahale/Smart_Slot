function submitCourse() {
    submitForm('addCourseForm', '/add_course', 'Error adding course');
}

function submitRoom() {
    submitForm('addRoomForm', '/add_room', 'Error adding room');
}

function submitForm(formId, endpoint, errorMessage) {
    const form = document.getElementById(formId);
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());
    
    fetch(endpoint, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(data => {
        if (data.message) {
            location.reload();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert(errorMessage);
    });
}
