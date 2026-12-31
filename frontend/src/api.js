
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

// Common function to communicate with FastAPI
async function apiRequest(endpoint, options = {}) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, options)

  if (!response.ok) {
    let errorMessage = 'Something went wrong'

    try {
      const errorData = await response.json()
      errorMessage = errorData.detail || errorMessage
    } catch {
      errorMessage = response.statusText || errorMessage
    }

    throw new Error(errorMessage)
  }

  return response.json()
}

// Get all invoices
export function getInvoices() {
  return apiRequest('/invoices')
}

// Get invoices requiring manual review
export function getPendingReviews() {
  return apiRequest('/invoices/review')
}

// Get a particular invoice
export function getInvoiceById(invoiceId) {
  return apiRequest(`/invoices/${invoiceId}`)
}

// Upload and process a PDF invoice
export function uploadInvoice(file) {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest('/invoices/upload', {
    method: 'POST',
    body: formData,
  })
}

// Approve or reject an invoice
export function reviewInvoice(invoiceId, decision, reviewerComment = '') {
  return apiRequest(`/invoices/${invoiceId}/review`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      decision,
      reviewer_comment: reviewerComment,
    }),
  })
}

// Get all audit logs
export function getAuditLogs() {
  return apiRequest('/audit-logs')
}

// Get audit history for a particular invoice
export function getInvoiceAudit(invoiceId) {
  return apiRequest(`/invoices/${invoiceId}/audit`)
}

 
// Delete one invoice and its associated audit history.
export function deleteInvoice(invoiceId) {
  return apiRequest(`/invoices/${invoiceId}`, {
    method: 'DELETE',
  })
}

// Clear all invoice records and audit history for a fresh demo.
export function resetInvoices() {
  return apiRequest('/invoices', {
    method: 'DELETE',
  })
}
