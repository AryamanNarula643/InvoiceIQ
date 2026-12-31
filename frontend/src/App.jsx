
import { useState, useEffect } from 'react'
import './App.css'
import { getInvoices, getPendingReviews, getAuditLogs, getInvoiceAudit, reviewInvoice, uploadInvoice, deleteInvoice, resetInvoices } from './api'

const navigation = [
  { name: 'Overview', icon: '▦' },
  { name: 'Invoices', icon: '▤' },
  { name: 'Upload Invoice', icon: '↑' },
  { name: 'Manual Review', icon: '◷' },
  { name: 'Audit Logs', icon: '◉' },
]

function App() {
  const [userName, setUserName] = useState(() => localStorage.getItem('invoiceiq_user') || '')
  const [loginName, setLoginName] = useState('')
  const [activePage, setActivePage] = useState('Overview')
  const [theme, setTheme] = useState('dark')
  const [selectedInvoice, setSelectedInvoice] = useState(null)
  const [selectedInvoiceAudit, setSelectedInvoiceAudit] = useState([])
  const [detailAuditLoading, setDetailAuditLoading] = useState(false)
  const [detailAuditError, setDetailAuditError] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [uploadLoading, setUploadLoading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const [uploadResult, setUploadResult] = useState(null)

  // Manual review and audit log state
  const [pendingReviews, setPendingReviews] = useState([])
  const [reviewLoading, setReviewLoading] = useState(false)
  const [reviewError, setReviewError] = useState('')
  const [reviewComments, setReviewComments] = useState({})
  const [reviewSubmitting, setReviewSubmitting] = useState(null)
  const [reviewMessage, setReviewMessage] = useState('')
  const [auditLogs, setAuditLogs] = useState([])
  const [auditLoading, setAuditLoading] = useState(false)
  const [auditError, setAuditError] = useState('')

  // Backend invoice data
  const [invoices, setInvoices] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Fetch invoices from FastAPI
  async function loadInvoices() {
    try {
      setLoading(true)
      setError('')

      const data = await getInvoices()
      setInvoices(data)
    } catch (err) {
      console.error('Failed to fetch invoices:', err)
      setError(err.message || 'Unable to load invoices.')
    } finally {
      setLoading(false)
    }
  }

  // Handle PDF selection and upload
  function handleFileChange(event) {
    const file = event.target.files?.[0] || null
    setUploadError('')
    setUploadResult(null)

    if (file && (file.type !== 'application/pdf' || !file.name.toLowerCase().endsWith('.pdf'))) {
      setSelectedFile(null)
      setUploadError('Please select a valid PDF file.')
      event.target.value = ''
      return
    }

    setSelectedFile(file)
  }

  async function handleUpload() {
    if (!selectedFile) {
      setUploadError('Select a PDF file before uploading.')
      return
    }

    try {
      setUploadLoading(true)
      setUploadError('')
      setUploadResult(null)

      const result = await uploadInvoice(selectedFile)
      setUploadResult(result)
      setSelectedFile(null)

      // Refresh all affected views after processing the invoice.
      await Promise.all([
        loadInvoices(),
        loadPendingReviews(),
        loadAuditLogs()
      ])
    } catch (err) {
      console.error('Invoice upload failed:', err)
      setUploadError(err.message || 'Invoice upload failed. Please try again.')
    } finally {
      setUploadLoading(false)
    }
  }


  async function handleDeleteInvoice(invoice) {
    const confirmed = window.confirm(`Delete invoice ${invoice.invoice_number} and its audit history? This cannot be undone.`)
    if (!confirmed) return
    try {
      await deleteInvoice(invoice.id)
      if (selectedInvoice?.id === invoice.id) {
        setSelectedInvoice(null)
        setSelectedInvoiceAudit([])
      }
      await Promise.all([loadInvoices(), loadPendingReviews(), loadAuditLogs()])
    } catch (err) {
      window.alert(err.message || 'Unable to delete invoice.')
    }
  }

  async function handleResetInvoices() {
    const confirmed = window.confirm('Reset the demo? This permanently deletes ALL invoices and ALL audit logs, including rejected upload attempts. Vendor and purchase-order records will remain.')
    if (!confirmed) return
    try {
      const result = await resetInvoices()
      setSelectedInvoice(null)
      setSelectedInvoiceAudit([])
      setPendingReviews([])
      setAuditLogs([])
      setUploadResult(null)
      await Promise.all([loadInvoices(), loadPendingReviews(), loadAuditLogs()])
      window.alert(`Demo reset complete. ${result.deleted_invoices} invoice(s) deleted.`)
    } catch (err) {
      window.alert(err.message || 'Unable to reset invoice data.')
    }
  }

  function handleLogin(event) {
    event.preventDefault()
    const name = loginName.trim()
    if (!name) return
    localStorage.setItem('invoiceiq_user', name)
    setUserName(name)
  }

  function handleLogout() {
    localStorage.removeItem('invoiceiq_user')
    setUserName('')
    setLoginName('')
  }

  // Fetch invoice records when the app starts
  useEffect(() => {
    loadInvoices()
  }, [])

  async function loadPendingReviews() {
    try {
      setReviewLoading(true)
      setReviewError('')
      setReviewMessage('')
      const data = await getPendingReviews()
      setPendingReviews(data)
    } catch (err) {
      console.error('Failed to fetch pending reviews:', err)
      setReviewError(err.message || 'Unable to load pending reviews.')
    } finally {
      setReviewLoading(false)
    }
  }

  async function loadAuditLogs() {
    try {
      setAuditLoading(true)
      setAuditError('')
      const data = await getAuditLogs()
      setAuditLogs(data)
    } catch (err) {
      console.error('Failed to fetch audit logs:', err)
      setAuditError(err.message || 'Unable to load audit logs.')
    } finally {
      setAuditLoading(false)
    }
  }

  useEffect(() => {
    if (activePage === 'Manual Review') loadPendingReviews()
    if (activePage === 'Audit Logs') loadAuditLogs()
  }, [activePage])

  async function handleReview(invoiceId, decision) {
    const comment = (reviewComments[invoiceId] || '').trim()

    if (!comment) {
      setReviewMessage('Please enter a reviewer comment before submitting the decision.')
      return
    }

    try {
      setReviewSubmitting(invoiceId)
      setReviewMessage('')
      await reviewInvoice(invoiceId, decision, comment)
      setReviewMessage(`Invoice #${invoiceId} was ${decision}.`)
      await Promise.all([loadPendingReviews(), loadInvoices(), loadAuditLogs()])
    } catch (err) {
      console.error('Failed to submit invoice review:', err)
      setReviewMessage(err.message || 'Unable to submit the review decision.')
    } finally {
      setReviewSubmitting(null)
    }
  }

  function handleMouseMove(event) {
    document.documentElement.style.setProperty(
      '--mouse-x',
      `${event.clientX}px`
    )

    document.documentElement.style.setProperty(
      '--mouse-y',
      `${event.clientY}px`
    )
  }

  function toggleTheme() {
    setTheme(current => current === 'dark' ? 'light' : 'dark')
  }

  // Calculate dashboard statistics from actual backend data
  const approved = invoices.filter(
    invoice => invoice.status === 'approved'
  ).length

  const pending = invoices.filter(
    invoice => invoice.status === 'manual_review'
  ).length

  const rejected = invoices.filter(
    invoice => invoice.status === 'rejected'
  ).length

  const totalInvoiceValue = invoices.reduce(
    (sum, invoice) => sum + Number(invoice.total_amount || 0), 0
  )

  const decidedInvoices = approved + rejected
  const approvalRate = decidedInvoices > 0
    ? Math.round((approved / decidedInvoices) * 100)
    : 0

  async function openInvoiceDetails(invoice) {
    setSelectedInvoice(invoice)
    setSelectedInvoiceAudit([])
    setDetailAuditError('')
    setDetailAuditLoading(true)

    try {
      const history = await getInvoiceAudit(invoice.id)
      setSelectedInvoiceAudit(Array.isArray(history) ? history : [])
    } catch (err) {
      console.error('Failed to load invoice audit history:', err)
      setDetailAuditError(err.message || 'Unable to load invoice audit history.')
    } finally {
      setDetailAuditLoading(false)
    }
  }

  // Format backend invoice dates
  function formatDate(date) {
    if (!date) return 'N/A'

    return new Date(`${date}T00:00:00`).toLocaleDateString(
      'en-IN',
      {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      }
    )
  }

  // Format invoice amounts
  function formatAmount(amount, currency = 'INR') {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency,
      maximumFractionDigits: 2,
    }).format(amount || 0)
  }

  // Convert backend status into readable text
  function formatStatus(status) {
    if (!status) return 'Unknown'

    return status
      .split('_')
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ')
  }

  if (!userName) {
    return (
      <div className={`app-shell ${theme === 'light' ? 'light-mode' : ''}`}>
        <main className="main-content" style={{ display: 'grid', placeItems: 'center', minHeight: '100vh', padding: '24px' }}>
          <form className="content-card" onSubmit={handleLogin} style={{ width: 'min(420px, 100%)', boxSizing: 'border-box' }}>
            <div className="brand-icon" style={{ marginBottom: '20px' }}>IQ</div>
            <p className="eyebrow">ACCOUNTS PAYABLE MANAGEMENT</p>
            <h1>Welcome to InvoiceIQ</h1>
            <p className="subtitle">Enter your name to access the demo workspace.</p>
            <label htmlFor="login-name">Your name</label>
            <input id="login-name" value={loginName} onChange={event => setLoginName(event.target.value)} placeholder="Enter your name" required maxLength={60} style={{ display: 'block', width: '100%', boxSizing: 'border-box', margin: '10px 0 18px', padding: '12px', borderRadius: '8px' }} />
            <button className="primary-button" type="submit" disabled={!loginName.trim()}>Enter workspace</button>
            <p style={{ fontSize: '12px', marginTop: '18px' }}>Demo access is open. Name entry is not password-based security.</p>
          </form>
        </main>
      </div>
    )
  }

  return (
    <div
      className={`app-shell ${theme === 'light' ? 'light-mode' : ''}`}
      onMouseMove={handleMouseMove}
    >
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">IQ</div>
          <div>
            <h2>InvoiceIQ</h2>
            <span>AP AUTOMATION</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map(item => (
            <button
              key={item.name}
              className={`nav-item ${
                activePage === item.name ? 'active' : ''
              }`}
              onClick={() => setActivePage(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="status-dot"></span>
            <div>
              <strong>InvoiceIQ System</strong>
              <small>Local environment</small>
            </div>
          </div>

          <div className="profile">
            <div className="avatar">{userName.slice(0, 2).toUpperCase()}</div>
            <div>
              <strong>{userName}</strong>
              <small>Administrator access</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace /</span>
            <strong>{activePage}</strong>
          </div>

          <div className="topbar-right">
            <button className="theme-toggle" onClick={toggleTheme}>
              {theme === 'dark' ? '☀ Light Mode' : '☾ Dark Mode'}
            </button>

            <span className="environment">DEMO ENVIRONMENT</span>
            <div className="avatar">{userName.slice(0, 2).toUpperCase()}</div>
            <button className="secondary-button" onClick={handleLogout}>Log out</button>
          </div>
        </header>

        <div className="page-content">
          {activePage === 'Overview' && (
            <>
              <section className="welcome-section">
                <div>
                  <p className="eyebrow">
                    ACCOUNTS PAYABLE MANAGEMENT
                  </p>
                  <h1>Dashboard Overview</h1>
                  <p className="subtitle">
                    Monitor invoices, validation decisions and review activity.
                  </p>
                </div>

                <button
                  className="primary-button"
                  onClick={() => setActivePage('Upload Invoice')}
                >
                  + Upload Invoice
                </button>
              </section>

              {loading ? (
                <section className="content-card">
                  <p>Loading invoice data from InvoiceIQ backend...</p>
                </section>
              ) : error ? (
                <section className="content-card">
                  <h2>Unable to load invoices</h2>
                  <p>{error}</p>
                  <button
                    className="primary-button"
                    onClick={loadInvoices}
                  >
                    Try Again
                  </button>
                </section>
              ) : (
                <>
                  <section className="stats-grid">
                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Total Invoices</span>
                        <span className="stat-icon blue">▤</span>
                      </div>
                      <h2>{invoices.length}</h2>
                      <p>Invoices processed</p>
                    </div>

                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Approved</span>
                        <span className="stat-icon green">✓</span>
                      </div>
                      <h2>{approved}</h2>
                      <p>Successfully validated</p>
                    </div>

                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Manual Review</span>
                        <span className="stat-icon orange">◷</span>
                      </div>
                      <h2>{pending}</h2>
                      <p>Require human attention</p>
                    </div>

                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Rejected</span>
                        <span className="stat-icon red">×</span>
                      </div>
                      <h2>{rejected}</h2>
                      <p>Failed validation checks</p>
                    </div>

                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Total Invoice Value</span>
                        <span className="stat-icon blue">₹</span>
                      </div>
                      <h2 style={{ fontSize: '22px' }}>{formatAmount(totalInvoiceValue)}</h2>
                      <p>Combined value of recorded invoices</p>
                    </div>

                    <div className="stat-card">
                      <div className="stat-heading">
                        <span>Approval Rate</span>
                        <span className="stat-icon green">%</span>
                      </div>
                      <h2>{approvalRate}%</h2>
                      <p>Of invoices with a final decision</p>
                    </div>
                  </section>

                  <section className="content-card">
                    <div className="section-heading">
                      <div>
                        <h2>Recent Invoices</h2>
                        <p>
                          Overview of recently processed invoices
                        </p>
                      </div>

                      <button
                        className="secondary-button"
                        onClick={() => setActivePage('Invoices')}
                      >
                        View all invoices →
                      </button>
                    </div>

                    <div className="table-wrapper">
                      <table>
                        <thead>
                          <tr>
                            <th>INVOICE ID</th>
                            <th>VENDOR</th>
                            <th>DATE</th>
                            <th>AMOUNT</th>
                            <th>STATUS</th>
                          </tr>
                        </thead>

                        <tbody>
                          {invoices.map(invoice => (
                            <tr key={invoice.id}>
                              <td className="invoice-id">
                                {invoice.invoice_number}
                              </td>

                              <td>
                                Vendor #{invoice.vendor_id}
                              </td>

                              <td>
                                {formatDate(invoice.invoice_date)}
                              </td>

                              <td className="amount">
                                {formatAmount(
                                  invoice.total_amount,
                                  invoice.currency
                                )}
                              </td>

                              <td>
                                <span
                                  className={`status-badge ${
                                    invoice.status.replaceAll('_', '-')
                                  }`}
                                >
                                  {formatStatus(invoice.status)}
                                </span>
                              </td>
                            </tr>
                          ))}

                          {invoices.length === 0 && (
                            <tr>
                              <td colSpan="5">
                                No invoices found in the database.
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </section>

                  <section className="info-grid">
                    <div className="content-card info-card">
                      <span className="info-symbol">✦</span>
                      <div>
                        <h3>AI-Powered Extraction</h3>
                        <p>
                          Invoice data is extracted using a locally
                          running Qwen language model.
                        </p>
                      </div>
                    </div>

                    <div className="content-card info-card">
                      <span className="info-symbol">✓</span>
                      <div>
                        <h3>Automated Validation</h3>
                        <p>
                          Vendor, purchase order and duplicate checks
                          determine invoice decisions.
                        </p>
                      </div>
                    </div>
                  </section>
                </>
              )}
            </>
          )}

          {activePage !== 'Overview' && (
            <section className="placeholder-page">
              <p className="eyebrow">INVOICEIQ WORKSPACE</p>
              <h1>{activePage}</h1>
              {activePage === 'Invoices' && (
                <p className="subtitle">
                  View, track and inspect invoices processed by InvoiceIQ.
                </p>
              )}

              {activePage === 'Invoices' && (
                <>
                  <section className="welcome-section">
                    <div>
                      <p className="eyebrow">ACCOUNTS PAYABLE MANAGEMENT</p>
                      <h1>All Invoices</h1>
                      <p className="subtitle">
                        View and inspect invoices stored in the InvoiceIQ database.
                      </p>
                    </div>

                    <button
                      className="primary-button"
                      onClick={() => setActivePage('Upload Invoice')}
                    >
                      + Upload Invoice
                    </button>
                  </section>

                  {loading ? (
                    <section className="content-card">
                      <p>Loading invoices...</p>
                    </section>
                  ) : error ? (
                    <section className="content-card">
                      <h2>Unable to load invoices</h2>
                      <p>{error}</p>
                      <button className="primary-button" onClick={loadInvoices}>
                        Try Again
                      </button>
                    </section>
                  ) : (
                    <section className="content-card">
                      <div className="section-heading">
                        <div>
                          <h2>Invoice Records</h2>
                          <p>{invoices.length} invoices found in the database</p>
                        </div>
                        <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                          <button className="secondary-button" onClick={() => Promise.all([loadInvoices(), loadPendingReviews(), loadAuditLogs()])}>Refresh</button>
                          <button className="secondary-button" onClick={handleResetInvoices} disabled={loading}>Reset All Invoices</button>
                        </div>
                      </div>

                      <div className="table-wrapper">
                        <table>
                          <thead>
                            <tr>
                              <th>INVOICE ID</th>
                              <th>VENDOR</th>
                              <th>INVOICE DATE</th>
                              <th>DUE DATE</th>
                              <th>AMOUNT</th>
                              <th>STATUS</th>
                              <th>ACTION</th>
                            </tr>
                          </thead>
                          <tbody>
                            {invoices.map(invoice => (
                              <tr key={invoice.id}>
                                <td className="invoice-id">
                                  {invoice.invoice_number}
                                </td>
                                <td>Vendor #{invoice.vendor_id}</td>
                                <td>{formatDate(invoice.invoice_date)}</td>
                                <td>{formatDate(invoice.due_date)}</td>
                                <td className="amount">
                                  {formatAmount(invoice.total_amount, invoice.currency)}
                                </td>
                                <td>
                                  <span
                                    className={`status-badge ${
                                      (invoice.status || '').replaceAll('_', '-')
                                    }`}
                                  >
                                    {formatStatus(invoice.status)}
                                  </span>
                                </td>
                                <td>
                                  <button
                                    className="secondary-button"
                                    onClick={() => openInvoiceDetails(invoice)}
                                  >
                                    View Details
                                  </button>
                                  <button className="secondary-button" style={{ marginLeft: '8px' }} onClick={() => handleDeleteInvoice(invoice)}>Delete</button>
                                </td>
                              </tr>
                            ))}

                            {invoices.length === 0 && (
                              <tr>
                                <td colSpan="7">
                                  No invoices found in the database.
                                </td>
                              </tr>
                            )}
                          </tbody>
                        </table>
                      </div>
                    </section>
                  )}

                  {selectedInvoice && (
                    <section className="content-card" style={{ marginTop: '24px' }}>
                      <div className="section-heading">
                        <div>
                          <p className="eyebrow">INVOICE RECORD</p>
                          <h2>Invoice Details</h2>
                          <p>{selectedInvoice.invoice_number}</p>
                        </div>
                        <button
                          className="secondary-button"
                          onClick={() => {
                            setSelectedInvoice(null)
                            setSelectedInvoiceAudit([])
                            setDetailAuditError('')
                          }}
                        >
                          Close Details
                        </button>
                      </div>

                      <div className="stats-grid">
                        <div className="stat-card">
                          <div className="stat-heading">Invoice ID</div>
                          <h2>{selectedInvoice.id}</h2>
                        </div>
                        <div className="stat-card">
                          <div className="stat-heading">Vendor ID</div>
                          <h2>{selectedInvoice.vendor_id ?? 'N/A'}</h2>
                        </div>
                        <div className="stat-card">
                          <div className="stat-heading">Purchase Order ID</div>
                          <h2>{selectedInvoice.purchase_order_id ?? 'N/A'}</h2>
                        </div>
                        <div className="stat-card">
                          <div className="stat-heading">Total Amount</div>
                          <h2 style={{ fontSize: '20px' }}>
                            {formatAmount(selectedInvoice.total_amount, selectedInvoice.currency)}
                          </h2>
                        </div>
                      </div>

                      <div className="content-card" style={{ marginTop: '18px' }}>
                        <h3>Financial &amp; Invoice Information</h3>
                        <div className="table-wrapper">
                          <table>
                            <tbody>
                              <tr><th>Invoice Number</th><td>{selectedInvoice.invoice_number}</td></tr>
                              <tr><th>Invoice Date</th><td>{formatDate(selectedInvoice.invoice_date)}</td></tr>
                              <tr><th>Due Date</th><td>{formatDate(selectedInvoice.due_date)}</td></tr>
                              <tr><th>Subtotal</th><td>{formatAmount(selectedInvoice.subtotal, selectedInvoice.currency)}</td></tr>
                              <tr><th>Tax</th><td>{formatAmount(selectedInvoice.tax, selectedInvoice.currency)}</td></tr>
                              <tr><th>Total Amount</th><td>{formatAmount(selectedInvoice.total_amount, selectedInvoice.currency)}</td></tr>
                              <tr><th>Currency</th><td>{selectedInvoice.currency || 'INR'}</td></tr>
                              <tr>
                                <th>Status</th>
                                <td>
                                  <span className={`status-badge ${(selectedInvoice.status || '').replaceAll('_', '-')}`}>
                                    {formatStatus(selectedInvoice.status)}
                                  </span>
                                </td>
                              </tr>
                              <tr><th>Reviewed At</th><td>{selectedInvoice.reviewed_at ? new Date(selectedInvoice.reviewed_at).toLocaleString('en-IN') : 'Not manually reviewed'}</td></tr>
                              <tr><th>Reviewer Comment</th><td>{selectedInvoice.reviewer_comment || 'No reviewer comment'}</td></tr>
                            </tbody>
                          </table>
                        </div>
                      </div>

                      <div style={{ marginTop: '22px' }}>
                        <h3>Invoice Audit History</h3>
                        {detailAuditLoading ? (
                          <p>Loading invoice audit history...</p>
                        ) : detailAuditError ? (
                          <p role="alert">{detailAuditError}</p>
                        ) : selectedInvoiceAudit.length > 0 ? (
                          <div className="table-wrapper">
                            <table>
                              <thead>
                                <tr>
                                  <th>EVENT</th>
                                  <th>DECISION</th>
                                  <th>REASON / COMMENT</th>
                                  <th>DATE &amp; TIME</th>
                                </tr>
                              </thead>
                              <tbody>
                                {selectedInvoiceAudit.map((event, index) => (
                                  <tr key={event.id ?? index}>
                                    <td>{event.event_type || event.action || 'Invoice event'}</td>
                                    <td>{event.decision ? formatStatus(event.decision) : 'N/A'}</td>
                                    <td style={{ whiteSpace: 'normal' }}>{event.reason || event.reviewer_comment || 'No reason recorded'}</td>
                                    <td>{event.created_at ? new Date(event.created_at).toLocaleString('en-IN') : 'N/A'}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <p>No audit events were returned for this invoice.</p>
                        )}
                      </div>
                    </section>
                  )}
                </>
              )}

              {activePage === 'Upload Invoice' && (
                <>
                  <section className="welcome-section">
                    <div>
                      <p className="eyebrow">AI-POWERED DOCUMENT PROCESSING</p>
                      <h1>Upload Invoice</h1>
                      <p className="subtitle">Upload a PDF invoice to extract its details and run validation through InvoiceIQ.</p>
                    </div>
                  </section>

                  <section className="content-card">
                    <h2>Select an invoice PDF</h2>
                    <p>Only PDF files are supported. The file will be sent to the InvoiceIQ backend for processing.</p>

                    <div style={{ marginTop: '24px', padding: '28px', border: '1px dashed rgba(155, 117, 245, 0.55)', borderRadius: '12px', textAlign: 'center' }}>
                      <div style={{ fontSize: '32px', marginBottom: '12px' }}>↑</div>
                      <p style={{ marginBottom: '16px' }}>Choose a PDF invoice from your computer</p>
                      <input
                        type="file"
                        accept=".pdf,application/pdf"
                        onChange={handleFileChange}
                        disabled={uploadLoading}
                        style={{ maxWidth: '100%' }}
                      />
                      {selectedFile && (
                        <p style={{ marginTop: '16px' }}>
                          <strong>Selected:</strong> {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
                        </p>
                      )}
                    </div>

                    {uploadError && (
                      <p role="alert" style={{ color: '#ef7777', marginTop: '16px' }}>{uploadError}</p>
                    )}

                    <button
                      className="primary-button"
                      onClick={handleUpload}
                      disabled={!selectedFile || uploadLoading}
                      style={{ marginTop: '20px', opacity: !selectedFile || uploadLoading ? 0.6 : 1 }}
                    >
                      {uploadLoading ? 'Processing invoice...' : 'Upload and Process'}
                    </button>
                  </section>

                  {uploadResult && (
                    <section className="content-card" style={{ marginTop: '24px' }}>
                      <div className="section-heading">
                        <div>
                          <p className="eyebrow">PROCESSING SUMMARY</p>
                          <h2>Invoice Processing Result</h2>
                          <p>{uploadResult.filename || 'Uploaded invoice'} · {uploadResult.extraction_method || 'Extraction method not reported'}</p>
                        </div>
                        <span className={`status-badge ${(uploadResult.decision || uploadResult.status || '').replaceAll('_', '-')}`}>
                          {formatStatus(uploadResult.decision || uploadResult.status || 'Processed')}
                        </span>
                      </div>

                      {uploadResult.invoice_data && (
                        <>
                          <div className="stats-grid" style={{ marginTop: '18px' }}>
                            <div className="stat-card">
                              <div className="stat-heading">Invoice Number</div>
                              <h2 style={{ fontSize: '18px' }}>{uploadResult.invoice_data.invoice_number || 'Not extracted'}</h2>
                            </div>
                            <div className="stat-card">
                              <div className="stat-heading">Vendor</div>
                              <h2 style={{ fontSize: '17px' }}>{uploadResult.invoice_data.vendor_name || 'Not extracted'}</h2>
                            </div>
                            <div className="stat-card">
                              <div className="stat-heading">Invoice Amount</div>
                              <h2 style={{ fontSize: '20px' }}>{formatAmount(uploadResult.invoice_data.total_amount, uploadResult.invoice_data.currency || 'INR')}</h2>
                            </div>
                            <div className="stat-card">
                              <div className="stat-heading">Database Invoice ID</div>
                              <h2>{uploadResult.invoice_id ?? 'N/A'}</h2>
                            </div>
                          </div>

                          <div style={{ marginTop: '18px' }}>
                            <h3>Validation Checks</h3>
                            {Array.isArray(uploadResult.checks) && uploadResult.checks.length > 0 ? (
                              <div className="table-wrapper">
                                <table>
                                  <thead><tr><th>CHECK</th><th>RESULT</th></tr></thead>
                                  <tbody>
                                    {uploadResult.checks.map((check, index) => (
                                      <tr key={`${check.check || 'check'}-${index}`}>
                                        <td>{formatStatus(check.check || 'Validation')}</td>
                                        <td>
                                          <span className={`status-badge ${check.status === 'passed' ? 'approved' : 'rejected'}`}>
                                            {formatStatus(check.status)}
                                          </span>
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            ) : (
                              <p>No individual validation checks were returned.</p>
                            )}
                          </div>
                        </>
                      )}

                      {uploadResult.reason && (
                        <p style={{ marginTop: '16px' }}>
                          <strong>Decision reason:</strong> {uploadResult.reason}
                        </p>
                      )}

                      <details style={{ marginTop: '18px' }}>
                        <summary style={{ cursor: 'pointer' }}>View raw backend response</summary>
                        <pre style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', padding: '16px', borderRadius: '8px', background: 'rgba(127, 127, 127, 0.10)', fontSize: '13px' }}>
                          {JSON.stringify(uploadResult, null, 2)}
                        </pre>
                      </details>
                    </section>
                  )}
                </>
              )}

              {activePage === 'Manual Review' && (
                <>
                  <section className="welcome-section">
                    <div>
                      <p className="eyebrow">HUMAN-IN-THE-LOOP CONTROL</p>
                      <h1>Manual Review</h1>
                      <p className="subtitle">
                        Inspect invoices flagged by automated validation and record the final decision.
                      </p>
                    </div>
                    <button className="secondary-button" onClick={loadPendingReviews}>
                      Refresh Reviews
                    </button>
                  </section>

                  {reviewMessage && (
                    <section className="content-card" style={{ marginBottom: '18px' }}>
                      <p>{reviewMessage}</p>
                    </section>
                  )}

                  {reviewLoading ? (
                    <section className="content-card"><p>Loading invoices requiring review...</p></section>
                  ) : reviewError ? (
                    <section className="content-card">
                      <h2>Unable to load pending reviews</h2>
                      <p>{reviewError}</p>
                      <button className="primary-button" onClick={loadPendingReviews}>Try Again</button>
                    </section>
                  ) : pendingReviews.length === 0 ? (
                    <section className="content-card">
                      <h2>No pending reviews</h2>
                      <p>
                        No saved invoices currently have the manual_review status.
                        If an uploaded invoice was flagged but is missing here,
                        check its processing result and database persistence status.
                      </p>
                      <button className="secondary-button" onClick={loadPendingReviews}>
                        Check Again
                      </button>
                    </section>
                  ) : (
                    <section className="content-card">
                      <div className="section-heading">
                        <div>
                          <h2>Invoices Awaiting Decision</h2>
                          <p>{pendingReviews.length} invoice(s) require manual review</p>
                        </div>
                        <span className="status-badge manual-review">Action Required</span>
                      </div>

                      {pendingReviews.map(invoice => (
                        <div key={invoice.id} className="stat-card" style={{ marginTop: '16px', padding: '22px' }}>
                          <div className="section-heading">
                            <div>
                              <h3>{invoice.invoice_number}</h3>
                              <p>Invoice ID: {invoice.id} · Vendor #{invoice.vendor_id}</p>
                            </div>
                            <span className="status-badge manual-review">Manual Review</span>
                          </div>

                          <div className="stats-grid" style={{ marginTop: '16px' }}>
                            <div>
                              <small>Invoice Date</small>
                              <h3>{formatDate(invoice.invoice_date)}</h3>
                            </div>
                            <div>
                              <small>Due Date</small>
                              <h3>{formatDate(invoice.due_date)}</h3>
                            </div>
                            <div>
                              <small>Purchase Order</small>
                              <h3>{invoice.purchase_order_id ?? 'Missing / Not linked'}</h3>
                            </div>
                            <div>
                              <small>Total Amount</small>
                              <h3>{formatAmount(invoice.total_amount, invoice.currency)}</h3>
                            </div>
                          </div>

                          <label style={{ display: 'block', marginTop: '20px', marginBottom: '8px' }}>
                            Reviewer comment (required)
                          </label>
                          <textarea
                            rows="3"
                            value={reviewComments[invoice.id] || ''}
                            onChange={event => setReviewComments(current => ({
                              ...current,
                              [invoice.id]: event.target.value
                            }))}
                            placeholder="Explain why this invoice is being approved or rejected..."
                            style={{ width: '100%', boxSizing: 'border-box', padding: '12px', borderRadius: '8px', border: '1px solid rgba(155,117,245,.45)', background: 'rgba(127,127,127,.08)', color: 'inherit', font: 'inherit' }}
                            disabled={reviewSubmitting === invoice.id}
                          />

                          <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', marginTop: '14px' }}>
                            <button
                              className="primary-button"
                              onClick={() => handleReview(invoice.id, 'approved')}
                              disabled={reviewSubmitting === invoice.id}
                            >
                              {reviewSubmitting === invoice.id ? 'Saving...' : 'Approve Invoice'}
                            </button>
                            <button
                              className="secondary-button"
                              onClick={() => handleReview(invoice.id, 'rejected')}
                              disabled={reviewSubmitting === invoice.id}
                            >
                              Reject Invoice
                            </button>
                          </div>
                        </div>
                      ))}
                    </section>
                  )}
                </>
              )}

              {activePage === 'Audit Logs' && (
                <>
                  <section className="welcome-section">
                    <div>
                      <p className="eyebrow">TRACEABILITY & COMPLIANCE</p>
                      <h1>Audit Logs</h1>
                      <p className="subtitle">
                        Review the recorded invoice processing and manual decision history.
                      </p>
                    </div>
                    <button className="secondary-button" onClick={loadAuditLogs}>Refresh Logs</button>
                  </section>

                  {auditLoading ? (
                    <section className="content-card"><p>Loading audit history...</p></section>
                  ) : auditError ? (
                    <section className="content-card">
                      <h2>Unable to load audit logs</h2>
                      <p>{auditError}</p>
                      <button className="primary-button" onClick={loadAuditLogs}>Try Again</button>
                    </section>
                  ) : (
                    <section className="content-card">
                      <div className="section-heading">
                        <div>
                          <h2>System Activity</h2>
                          <p>{auditLogs.length} audit event(s) returned by the backend</p>
                        </div>
                      </div>

                      <div className="table-wrapper">
                        <table>
                          <thead>
                            <tr>
                              <th>EVENT ID</th>
                              <th>INVOICE ID</th>
                              <th>EVENT TYPE</th>
                              <th>DECISION</th>
                              <th>REASON / COMMENT</th>
                              <th>DATE &amp; TIME</th>
                            </tr>
                          </thead>
                          <tbody>
                            {auditLogs.map(log => (
                              <tr key={log.id}>
                                <td>{log.id}</td>
                                <td>{log.invoice_id ?? 'N/A'}</td>
                                <td>{log.event_type || 'N/A'}</td>
                                <td>
                                  {log.decision ? (
                                    <span className={`status-badge ${log.decision.replaceAll('_', '-')}`}>
                                      {formatStatus(log.decision)}
                                    </span>
                                  ) : 'N/A'}
                                </td>
                                <td style={{ minWidth: '220px', whiteSpace: 'normal' }}>
                                  {log.reason || 'No reason recorded'}
                                </td>
                                <td>{log.created_at ? new Date(log.created_at).toLocaleString('en-IN') : 'N/A'}</td>
                              </tr>
                            ))}
                            {auditLogs.length === 0 && (
                              <tr><td colSpan="6">No audit events found.</td></tr>
                            )}
                          </tbody>
                        </table>
                      </div>
                    </section>
                  )}
                </>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
