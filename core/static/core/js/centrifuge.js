// static/core/js/centrifuge.js

class QuestionCentrifuge {
    constructor(questionId, wsUrl, token, channelName, staticUrl) {
        this.questionId = questionId;
        this.wsUrl = wsUrl;
        this.token = token;
        this.channelName = channelName;
        this.staticUrl = staticUrl;
        this.centrifuge = null;
        this.subscription = null;
        this.init();
    }

    init() {
        try {
            this.centrifuge = new Centrifuge(this.wsUrl, {
                token: this.token,
                debug: true
            });

            this.subscription = this.centrifuge.newSubscription(this.channelName);
            
            this.setupEventHandlers();
            
            this.centrifuge.connect();
            
            console.log('Centrifuge initialized for channel:', this.channelName);
            
            // Для отладки
            window.centrifugeInstance = this;
            
        } catch (error) {
            console.error('Failed to initialize Centrifuge:', error);
        }
    }

    setupEventHandlers() {
        const self = this;
        
        // Обработка подключения
        this.centrifuge.on('connected', function(ctx) {
            console.log('Connected to Centrifugo:', ctx);
        });

        this.centrifuge.on('disconnected', function(ctx) {
            console.log('Disconnected from Centrifugo:', ctx);
        });

        this.centrifuge.on('error', function(err) {
            console.error('Centrifuge error:', err);
        });

        // Обработка подписки
        this.subscription.on('subscribed', function(ctx) {
            console.log('Subscribed to channel:', ctx.channel);
        });

        // Обработка новых сообщений
        this.subscription.on('publication', function(msg) {
            console.log('New message received:', msg);
            self.handleNewAnswer(msg.data);
        });
    }

    handleNewAnswer(answerData) {
        console.log('Processing new answer:', answerData);
        
        // Создаем HTML для нового ответа
        const answerHtml = this.createAnswerHtml(answerData);
        
        // Добавляем новый ответ в начало списка
        const $answerListing = $('.a__listing');
        if ($answerListing.length > 0) {
            $answerListing.prepend(answerHtml);
        } else {
            // Если списка еще нет, создаем его
            $('.answer_the_question').append(`
                <div class="a__listing">${answerHtml}</div>
            `);
        }
        
        // Обновляем счетчик ответов
        this.updateAnswersCount();
        
        // Показываем уведомление
        this.showNotification('New answer added!');
        
        // Инициализируем обработчики событий для нового ответа
        this.initAnswerEventHandlers(answerData.id);
    }

    createAnswerHtml(answerData) {
        const avatarUrl = answerData.author.avatar_url || this.staticUrl;
        const createdDate = new Date(answerData.created_at).toLocaleString();
        
        return `
        <div class="a__content" id="answer-${answerData.id}" data-answer-id="${answerData.id}">
            <div class="a__aside">
                <img src="${avatarUrl}" alt="pic" class="a__image">
                <div class="answer-vote-controls" data-answer-id="${answerData.id}">
                    <button class="answer-vote-btn answer-upvote" 
                            data-vote-type="up" 
                            data-answer-id="${answerData.id}"
                            title="Upvote">
                        <i class="bi bi-arrow-up"></i>
                    </button>
                    <div class="answer-vote-count" id="answer-votes-count-${answerData.id}">
                        ${answerData.votes}
                    </div>
                    <button class="answer-vote-btn answer-downvote" 
                            data-vote-type="down" 
                            data-answer-id="${answerData.id}"
                            title="Downvote">
                        <i class="bi bi-arrow-down"></i>
                    </button>
                </div>
            </div>
            <div class="a__main">
                <p class="a__description">${this.escapeHtml(answerData.content)}</p>
                <div class="a__author">
                    <small>Answered by ${this.escapeHtml(answerData.author.username)} on ${createdDate}</small>
                </div>
            </div>
        </div>`;
    }

    updateAnswersCount() {
        const answersCount = $('.a__content').length;
        const $answersLink = $('.q__answers');
        if ($answersLink.length > 0) {
            $answersLink.text('answer (' + answersCount + ')');
        }
    }

    showNotification(message) {
        // Проверяем, нет ли уже уведомления
        if ($('.centrifuge-notification').length > 0) {
            return;
        }
        
        const notification = $(`
            <div class="centrifuge-notification">
                <div class="notification-content">
                    <i class="bi bi-check-circle"></i>
                    <span>${message}</span>
                </div>
            </div>
        `);
        
        notification.css({
            position: 'fixed',
            top: '20px',
            right: '20px',
            background: '#4CAF50',
            color: 'white',
            padding: '15px 20px',
            borderRadius: '5px',
            zIndex: '10000',
            boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
            animation: 'slideInRight 0.3s ease',
            display: 'flex',
            alignItems: 'center',
            gap: '10px'
        });
        
        $('body').append(notification);
        
        // Удаляем уведомление через 5 секунд
        setTimeout(() => {
            notification.fadeOut(500, function() {
                $(this).remove();
            });
        }, 5000);
    }

    initAnswerEventHandlers(answerId) {
        // Инициализация обработчиков голосования для нового ответа
        $(`#answer-${answerId} .answer-vote-btn`).off('click').on('click', function(e) {
            e.preventDefault();
            // Ваш существующий код для голосования
        });
    }

    escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, function(m) { return map[m]; });
    }

    disconnect() {
        if (this.subscription) {
            this.subscription.unsubscribe();
        }
        if (this.centrifuge) {
            this.centrifuge.disconnect();
        }
    }
}

// Функция инициализации Centrifuge на странице вопроса
function initQuestionCentrifuge(questionId, tokenUrl, staticAvatarUrl) {
    const channelName = `questions#${questionId}`;
    
    // Получаем токен для подключения к Centrifugo
    $.ajax({
        url: tokenUrl,
        method: 'POST',
        data: JSON.stringify({ channel: channelName }),
        contentType: 'application/json',
        success: function(data) {
            if (data.token && data.ws_url) {
                // Инициализируем Centrifuge
                new QuestionCentrifuge(
                    questionId,
                    data.ws_url,
                    data.token,
                    channelName,
                    staticAvatarUrl
                );
                console.log('Centrifuge connection established');
            } else {
                console.error('Invalid response from server:', data);
            }
        },
        error: function(xhr, status, error) {
            console.error('Failed to get Centrifugo token:', error);
            console.log('Response:', xhr.responseJSON);
        }
    });
}

window.initQuestionCentrifuge = initQuestionCentrifuge;