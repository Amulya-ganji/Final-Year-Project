(function() {
    // ---------- background canvas particles ----------
    const canvas = document.getElementById('bgCanvas');
    if (canvas) {
        const ctx = canvas.getContext('2d');
        let width, height;
        let particles = [];

        function initCanvas() {
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width;
            canvas.height = height;
            createParticles(70);
        }

        function createParticles(count) {
            particles = [];
            for (let i = 0; i < count; i++) {
                particles.push({
                    x: Math.random() * width,
                    y: Math.random() * height,
                    radius: Math.random() * 3 + 1.2,
                    speedX: (Math.random() - 0.5) * 0.18,
                    speedY: (Math.random() - 0.5) * 0.18,
                    color: `rgba(20, 135, 175, ${Math.random() * 0.3 + 0.1})`
                });
            }
        }

        function drawParticles() {
            ctx.clearRect(0, 0, width, height);
            ctx.fillStyle = '#ddf0f7';
            ctx.fillRect(0, 0, width, height);
            
            particles.forEach(p => {
                ctx.beginPath();
                ctx.arc(p.x, p.y, p.radius, 0, Math.PI*2);
                ctx.fillStyle = p.color;
                ctx.fill();
                
                p.x += p.speedX;
                p.y += p.speedY;
                
                if(p.x < 0 || p.x > width) p.speedX *= -1;
                if(p.y < 0 || p.y > height) p.speedY *= -1;
            });
            
            // Throttle animation for better performance
            setTimeout(() => {
                requestAnimationFrame(drawParticles);
            }, 16); // ~60fps
        }

        window.addEventListener('resize', ()=>{
            width = window.innerWidth;
            height = window.innerHeight;
            canvas.width = width; canvas.height = height;
            createParticles(70);
        });
        initCanvas();
        drawParticles();
    }

    // ------- scroll animations (optimized for performance) -------
    const revealItems = document.querySelectorAll(".animate-on-scroll");
    if (revealItems.length > 0) {
        // Use requestAnimationFrame for better performance
        let ticking = false;
        
        const observer = new IntersectionObserver((entries) => {
            // Batch DOM updates
            const elementsToAnimate = [];
            
            entries.forEach((entry) => {
                if (entry.isIntersecting && !entry.target.classList.contains("in-view")) {
                    elementsToAnimate.push(entry.target);
                }
            });
            
            if (elementsToAnimate.length > 0) {
                requestAnimationFrame(() => {
                    elementsToAnimate.forEach(element => {
                        element.classList.add("in-view");
                    });
                });
            }
        }, { 
            threshold: 0.15,
            rootMargin: "0px 0px -10px 0px",
            passive: true
        });
        
        revealItems.forEach((item) => observer.observe(item));
    }

    // navbar background change on scroll (optimized)
    const navbar = document.getElementById('mainNavbar');
    if (navbar) {
        let ticking = false;
        
        function updateNavbar() {
            if (window.scrollY > 25) {
                navbar.classList.add('scrolled');
            } else {
                navbar.classList.remove('scrolled');
            }
            ticking = false;
        }
        
        window.addEventListener('scroll', () => {
            if (!ticking) {
                requestAnimationFrame(updateNavbar);
                ticking = true;
            }
        }, { passive: true });
    }

    // add in-view to hero right away
    const hero = document.getElementById('hero');
    if (hero) {
        setTimeout(() => {
            hero.classList.add('in-view');
        }, 150);
    }

    // dropdown animation
    const dropdowns = document.querySelectorAll('.dropdown-toggle');
    dropdowns.forEach(drop => {
        drop.addEventListener('click', (e) => {
            const menu = e.target.nextElementSibling;
            if(menu) menu.classList.add('show');
        });
    });

    // smooth scroll for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
})();
