document.addEventListener('DOMContentLoaded', () => {
    // Chatbot Toggle
    const cbBtn = document.getElementById('chatbot-toggle-btn');
    const cbWidget = document.getElementById('chatbot-widget');
    const cbClose = document.getElementById('chatbot-close');
    const cbInput = document.getElementById('chatbot-input');
    const cbSend = document.getElementById('chatbot-send');
    const cbMessages = document.getElementById('chatbot-messages');

    if (cbBtn && cbWidget) {
        cbBtn.addEventListener('click', () => {
            cbWidget.style.display = 'flex';
            cbBtn.style.display = 'none';
        });

        cbClose.addEventListener('click', () => {
            cbWidget.style.display = 'none';
            cbBtn.style.display = 'flex';
        });

        const appendMessage = (text, sender) => {
            const msgDiv = document.createElement('div');
            msgDiv.className = `chat-message ${sender}`;
            msgDiv.textContent = text;
            cbMessages.appendChild(msgDiv);
            cbMessages.scrollTop = cbMessages.scrollHeight;
        };

        const sendMessage = async () => {
            const query = cbInput.value.trim();
            if (!query) return;

            appendMessage(query, 'user');
            cbInput.value = '';

            try {
                const response = await fetch('/api/chatbot/ask', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query })
                });

                const data = await response.json();
                if (data.response) {
                    appendMessage(data.response, 'bot');
                } else if (data.error) {
                    appendMessage('Error: ' + data.error, 'bot');
                }
            } catch (err) {
                appendMessage('Failed to connect to the Assistant.', 'bot');
            }
        };

        cbSend.addEventListener('click', sendMessage);
        cbInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
    }

    // Dynamic POS calculation
    const qtyInputs = document.querySelectorAll('.pos-qty');
    const gstInput = document.getElementById('gst_rate');
    
    const subtotalDisplay = document.getElementById('pos-subtotal-display');
    const gstAmountDisplay = document.getElementById('pos-gst-amount-display');
    const totalDisplay = document.getElementById('pos-total-display');
    
    if (qtyInputs.length > 0) {
        const calculateTotal = () => {
            let subtotal = 0;
            qtyInputs.forEach(input => {
                const qty = parseInt(input.value) || 0;
                const price = parseFloat(input.dataset.price) || 0;
                subtotal += qty * price;
            });
            
            const gstRate = parseFloat(gstInput ? gstInput.value : 18) || 0;
            const taxAmount = subtotal * (gstRate / 100);
            const totalWithGst = subtotal + taxAmount;
            
            if (subtotalDisplay) subtotalDisplay.textContent = `₹${subtotal.toFixed(2)}`;
            if (gstAmountDisplay) gstAmountDisplay.textContent = `₹${taxAmount.toFixed(2)}`;
            if (totalDisplay) totalDisplay.textContent = `₹${totalWithGst.toFixed(2)}`;
        };

        qtyInputs.forEach(input => input.addEventListener('input', calculateTotal));
        if (gstInput) gstInput.addEventListener('input', calculateTotal);
    }
});
