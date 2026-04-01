// Result page specific JavaScript
document.addEventListener('DOMContentLoaded', function() {
    // Initialize animations and interactions for result page
    
    // Smooth scroll animations for result items
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);
    
    // Observe all animate-on-scroll elements
    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
    
    // Interactive result items
    const resultItems = document.querySelectorAll('.result-item');
    resultItems.forEach(item => {
        item.addEventListener('mouseenter', function() {
            this.style.transform = 'translateX(8px) scale(1.02)';
        });
        
        item.addEventListener('mouseleave', function() {
            this.style.transform = 'translateX(0) scale(1)';
        });
    });
    
    // Insight items hover effects
    const insightItems = document.querySelectorAll('.insight-item');
    insightItems.forEach(item => {
        item.addEventListener('mouseenter', function() {
            const icon = this.querySelector('.insight-icon');
            if (icon) {
                icon.style.transform = 'scale(1.1) rotate(5deg)';
            }
        });
        
        item.addEventListener('mouseleave', function() {
            const icon = this.querySelector('.insight-icon');
            if (icon) {
                icon.style.transform = 'scale(1) rotate(0deg)';
            }
        });
    });
    
    // Back button animation
    const backBtn = document.querySelector('.back-btn');
    if (backBtn) {
        backBtn.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px) scale(1.05)';
        });
        
        backBtn.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    }
    
    
    addCopyButton();
    
    // Print functionality
    function addPrintButton() {
        const container = document.querySelector('main .container');
        if (container) {
            const printBtn = document.createElement('button');
            printBtn.className = 'print-results-btn';
            printBtn.innerHTML = '<i class="bi bi-printer"></i> Print Report';
            printBtn.style.cssText = `
                display: block;
                margin: 2rem auto;
                padding: 0.8rem 2rem;
                background: linear-gradient(135deg, #6c757d, #495057);
                color: white;
                border: none;
                border-radius: 50px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s ease;
            `;
            
            container.appendChild(printBtn);
            
            printBtn.addEventListener('click', function() {
                window.print();
            });
            
            printBtn.addEventListener('mouseenter', function() {
                this.style.transform = 'translateY(-2px) scale(1.05)';
            });
            
            printBtn.addEventListener('mouseleave', function() {
                this.style.transform = 'translateY(0) scale(1)';
            });
        }
    }
    
    addPrintButton();
});

// Print styles
window.addEventListener('beforeprint', function() {
    // Hide unnecessary elements for printing
    const elementsToHide = [
        'canvas#bgCanvas',
        'nav.navbar',
        'footer',
        '.back-btn',
        '.copy-results-btn',
        '.print-results-btn'
    ];
    
    elementsToHide.forEach(selector => {
        const element = document.querySelector(selector);
        if (element) {
            element.style.display = 'none';
        }
    });
    
    // Optimize layout for printing
    document.body.style.background = 'white';
    document.querySelectorAll('.result-card, .shap-card, .insights-card').forEach(card => {
        card.style.boxShadow = 'none';
        card.style.border = '1px solid #ccc';
    });
});

window.addEventListener('afterprint', function() {
    // Restore elements after printing
    location.reload();
});
