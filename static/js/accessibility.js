// Mobile menu toggle
function toggleMenu() {
    const navLinks = document.getElementById('navLinks');
    navLinks.classList.toggle('active');
}

// Close menu when clicking outside
document.addEventListener('click', function(event) {
    const navLinks = document.getElementById('navLinks');
    const menuToggle = document.querySelector('.menu-toggle');
    
    if (navLinks.classList.contains('active') && 
        !navLinks.contains(event.target) && 
        !menuToggle.contains(event.target)) {
        navLinks.classList.remove('active');
    }
});

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        
        const target = document.querySelector(this.getAttribute('href'));
        if (!target) return;
        
        window.scrollTo({
            top: target.offsetTop,
            behavior: 'smooth'
        });
    });
});

// Add active class to nav links based on current page
document.addEventListener('DOMContentLoaded', () => {
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-links a');
    
    navLinks.forEach(link => {
        const linkPath = link.getAttribute('href');
        if (linkPath === currentPath || 
            (linkPath === '/' && currentPath === '/') ||
            (currentPath.includes(linkPath) && linkPath !== '/')) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });
});

// Flash message close button
document.querySelectorAll('.close-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        this.parentElement.remove();
    });
});

// Form validation
const downloadForm = document.querySelector('.download-form');
if (downloadForm) {
    downloadForm.addEventListener('submit', function(e) {
        const urlInput = this.querySelector('input[name="url"]');
        const urlPattern = /^(https?:\/\/)?(www\.)?(snapchat\.com\/[a-zA-Z0-9\-._~:/?#[\]@!$&'()*+,;=]*)/i;
        
        if (!urlPattern.test(urlInput.value)) {
            e.preventDefault();
            
            // Create flash message
            const flashContainer = document.querySelector('.flash-messages');
            const alertDiv = document.createElement('div');
            alertDiv.classList.add('alert', 'alert-danger');
            alertDiv.innerHTML = `
                Please enter a valid Snapchat URL
                <span class="close-btn" onclick="this.parentElement.remove()">&times;</span>
            `;
            
            flashContainer.appendChild(alertDiv);
            
            // Scroll to flash message
            flashContainer.scrollIntoView({ behavior: 'smooth' });
        }
    });
}

// Add animation on scroll
const animateOnScroll = () => {
    const elements = document.querySelectorAll('.content-section');
    
    elements.forEach(element => {
        const elementPosition = element.getBoundingClientRect().top;
        const screenPosition = window.innerHeight / 1.3;
        
        if (elementPosition < screenPosition) {
            element.classList.add('fade-in');
        }
    });
};

window.addEventListener('scroll', animateOnScroll);
window.addEventListener('load', animateOnScroll);