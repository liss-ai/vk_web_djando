// Функция для показа уведомлений
function showNotification(message, type) {
    const alertClass = type === 'error' ? 'error' : 'success';
    const notification = `
        <div class="ajax-notification ${alertClass}">
            ${message}
            <button class="close-notification">&times;</button>
        </div>
    `;
    
    $('.ajax-notification').remove();
    $('body').append(notification);
    
    // Автоматическое скрытие через 5 секунд
    setTimeout(() => {
        $('.ajax-notification').remove();
    }, 5000);
    
    // Закрытие по клику
    $('.close-notification').click(function() {
        $(this).parent().remove();
    });
}

// Голосование за вопрос
$(document).on('click', '.vote-btn:not(.disabled)', function(e) {
    e.preventDefault();
    
    const $btn = $(this);
    const questionId = $btn.data('question-id');
    const voteType = $btn.data('vote-type');
    const $voteControls = $btn.closest('.vote-controls');
    const $voteCount = $voteControls.find('.vote-count');
    
    // Визуальная обратная связь
    $btn.addClass('loading').prop('disabled', true);
    
    $.ajax({
        url: `/api/question/${questionId}/vote/`,
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ vote_type: voteType }),
        success: function(response) {
            if (response.success) {
                // Обновляем счетчик голосов
                $voteCount.text(response.vote_data.total_votes);
                
                // Обновляем состояние кнопок
                if (response.vote_data.user_vote === 'up') {
                    $voteControls.find('.upvote').addClass('active');
                    $voteControls.find('.downvote').removeClass('active');
                } else if (response.vote_data.user_vote === 'down') {
                    $voteControls.find('.downvote').addClass('active');
                    $voteControls.find('.upvote').removeClass('active');
                } else {
                    $voteControls.find('.vote-btn').removeClass('active');
                }
                
                showNotification(response.message, 'success');
            } else {
                showNotification(response.error, 'error');
            }
        },
        error: function(xhr) {
            if (xhr.status === 403) {
                showNotification('Please login to vote', 'error');
            } else {
                showNotification('An error occurred', 'error');
            }
        },
        complete: function() {
            $btn.removeClass('loading').prop('disabled', false);
        }
    });
});

// Голосование за ответ
$(document).on('click', '.answer-vote-btn:not(.disabled)', function(e) {
    e.preventDefault();
    
    const $btn = $(this);
    const answerId = $btn.data('answer-id');
    const voteType = $btn.data('vote-type');
    const $voteControls = $btn.closest('.answer-vote-controls');
    const $voteCount = $voteControls.find('.answer-vote-count');
    
    // Визуальная обратная связь
    $btn.addClass('loading').prop('disabled', true);
    
    $.ajax({
        url: `/api/answer/${answerId}/vote/`,
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ vote_type: voteType }),
        success: function(response) {
            if (response.success) {
                // Обновляем счетчик голосов
                $voteCount.text(response.vote_data.total_votes);
                
                // Обновляем состояние кнопок
                if (response.vote_data.user_vote === 'up') {
                    $voteControls.find('.answer-upvote').addClass('active');
                    $voteControls.find('.answer-downvote').removeClass('active');
                } else if (response.vote_data.user_vote === 'down') {
                    $voteControls.find('.answer-downvote').addClass('active');
                    $voteControls.find('.answer-upvote').removeClass('active');
                } else {
                    $voteControls.find('.answer-vote-btn').removeClass('active');
                }
                
                showNotification(response.message, 'success');
            } else {
                showNotification(response.error, 'error');
            }
        },
        error: function(xhr) {
            if (xhr.status === 403) {
                showNotification('Please login to vote', 'error');
            } else {
                showNotification('An error occurred', 'error');
            }
        },
        complete: function() {
            $btn.removeClass('loading').prop('disabled', false);
        }
    });
});

// Отметка правильного ответа
$(document).on('click', '.mark-correct-btn', function(e) {
    e.preventDefault();
    
    const $btn = $(this);
    const answerId = $btn.data('answer-id');
    const questionId = $btn.data('question-id');
    const isCurrentlyCorrect = $btn.hasClass('active');
    const markAsCorrect = !isCurrentlyCorrect;
    
    // Визуальная обратная связь
    $btn.addClass('loading').prop('disabled', true);
    
    $.ajax({
        url: `/api/answer/${answerId}/mark_correct/`,
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ 
            question_id: questionId,
            mark_as_correct: markAsCorrect
        }),
        success: function(response) {
            if (response.success) {
                // Обновляем все кнопки правильного ответа
                $('.mark-correct-btn').each(function() {
                    const $currentBtn = $(this);
                    
                    if ($currentBtn.data('answer-id') === answerId) {
                        if (response.data.is_correct) {
                            $currentBtn.addClass('active').text('✓ Correct');
                        } else {
                            $currentBtn.removeClass('active').text('Mark as correct');
                        }
                    } else {
                        $currentBtn.removeClass('active').text('Mark as correct');
                    }
                });
                
                // Обновляем визуальное выделение правильного ответа
                $('.a__content').removeClass('correct-answer');
                if (response.data.is_correct) {
                    $(`.a__content[data-answer-id="${answerId}"]`).addClass('correct-answer');
                }
                
                showNotification(response.message, 'success');
            } else {
                showNotification(response.error, 'error');
            }
        },
        error: function(xhr) {
            if (xhr.status === 403) {
                showNotification('Only question author can mark answers as correct', 'error');
            } else {
                showNotification('An error occurred', 'error');
            }
        },
        complete: function() {
            $btn.removeClass('loading').prop('disabled', false);
        }
    });
});