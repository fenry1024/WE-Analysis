document.addEventListener('DOMContentLoaded', () => {
    const elems_menu = document.querySelectorAll('.sidenav');
    M.Sidenav.init(elems_menu);

    const modals = document.querySelectorAll('.modal');
    M.Modal.init(modals);

    const username = "admin";
    const password="123456";
    const elems = document.querySelectorAll(".modal");
    M.Modal.init(elems);
    sessionStorage.setItem("isLoggedIn", "false");
    document.getElementById("login-submit").addEventListener("click", function () {
        const usernameField = document.getElementById("username");
        const passwordField = document.getElementById("password");
    
        const input_username = usernameField.value;
        const input_password = passwordField.value;
        sessionStorage.setItem("isLoggedIn", "false");
        if (input_username === username && input_password === password) {
            sessionStorage.setItem("isLoggedIn", "true");
            usernameField.value = "";
            passwordField.value = "";
            history.replaceState(null, null, window.location.pathname);
            setTimeout(() => {
                window.location.href = "/WE-Analysis/admin";
            }, 100);
        } else {
            M.toast({ html: "Invalid username or password", classes: "red" });
        }
    });
    
});