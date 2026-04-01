// Section switching functionality
function showSection(section) {
    // Hide all sections
    document.getElementById('binary-section').classList.remove('active');
    document.getElementById('case-section').classList.remove('active');
    
    // Remove active class from all buttons
    document.querySelectorAll('.section-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected section
    if (section === 'binary') {
        document.getElementById('binary-section').classList.add('active');
        document.querySelectorAll('.section-btn')[0].classList.add('active');
    } else {
        document.getElementById('case-section').classList.add('active');
        document.querySelectorAll('.section-btn')[1].classList.add('active');
    }
    
    // Re-trigger animations for the newly visible section
    const newSection = document.getElementById(section + '-section');
    const animateElements = newSection.querySelectorAll('.animate-on-scroll');
    animateElements.forEach((el, index) => {
        el.style.animation = 'none';
        setTimeout(() => {
            el.style.animation = '';
        }, index * 100);
    });
}

// Image zoom functionality
function zoomImage(imageSrc) {
    const modal = document.getElementById('imageModal');
    const modalImage = document.getElementById('modalImage');
    modalImage.src = imageSrc;
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function closeModal() {
    const modal = document.getElementById('imageModal');
    modal.classList.remove('active');
    document.body.style.overflow = 'auto';
}

// Close modal on Escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        closeModal();
    }
});

// Prevent modal close when clicking on the image itself
document.getElementById('modalImage').addEventListener('click', (e) => {
    e.stopPropagation();
});
