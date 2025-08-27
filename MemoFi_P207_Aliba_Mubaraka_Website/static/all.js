function resetFormAfterSubmit(event) {
    const form = document.getElementById('login-form');
    // Prevent default form submission to handle custom reset
    event.preventDefault();

    fetch(form.action, {
        method: form.method,
        body: new FormData(form),
    })
        .then(response => response.json()) // Expect JSON response
        .then(data => {
            if (data.success) {
                // Show success message
                Swal.fire('Login Successful', data.message, 'success');
                form.reset(); // Clear form inputs
            } else {
                // Show error message
                Swal.fire('Error', data.message, 'error');
            }
        })
        .catch(error => {
            Swal.fire('Error', 'Something went wrong!', 'error');
        });
}