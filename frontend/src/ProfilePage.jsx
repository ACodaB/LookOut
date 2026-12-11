import { useState, useEffect } from 'react'
import sampleResume from './sample_resume.tex?raw'

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

const userProfile = {
  name: 'Xyz Abc',
  email: 'xyz@email.com',
  phone: 'country code + number',
  work_authorization: 'Places',
  education: 'DegreeName in Name, CollegeName (Expected month year | CGPA: x/10)',
  skills: 'x,y,z',
  resume_text: sampleResume,
}

export default function ProfilePage() {
  const [profile, setProfile] = useState(userProfile)
  const [status, setStatus] = useState('')

  useEffect(() => {
    fetch(`${API_BASE}/profile`)
      .then((r) => r.json())
      .then((data) => {
        if (data) setProfile({ ...userProfile, ...data })
      })
      .catch(() => {})
  }, [])

  const handleChange = (field) => (e) => {
    setProfile({ ...profile, [field]: e.target.value })
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setStatus('Saving...')
    try {
      const res = await fetch(`${API_BASE}/profile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(profile),
      })
      if (!res.ok) throw new Error('Save failed')
      setStatus('Saved ✓')
      setTimeout(() => setStatus(''), 2000)
    } catch {
      setStatus('Save failed — is the backend running?')
    }
  }

  const inputStyle = { width: '100%', padding: 8, marginTop: 4, marginBottom: 16, boxSizing: 'border-box' }
  const labelStyle = { fontWeight: 'bold', fontSize: 14 }

  return (
    <div>
      <p style={{ color: '#666' }}>
        This is stored locally and used to tailor resumes/cover letters and score job matches later.
        Nothing here is sent anywhere except to the LLM when you explicitly trigger those actions.
      </p>
      <form onSubmit={handleSave}>
        <label style={labelStyle}>Name</label>
        <input style={inputStyle} value={profile.name} onChange={handleChange('name')} required />

        <label style={labelStyle}>Email</label>
        <input style={inputStyle} type="email" value={profile.email} onChange={handleChange('email')} required />

        <label style={labelStyle}>Phone</label>
        <input style={inputStyle} value={profile.phone} onChange={handleChange('phone')} />

        <label style={labelStyle}>Work Authorization</label>
        <input
          style={inputStyle}
          placeholder="e.g. US Citizen, requires H1-B sponsorship, etc."
          value={profile.work_authorization}
          onChange={handleChange('work_authorization')}
        />

        <label style={labelStyle}>Education</label>
        <textarea style={{ ...inputStyle, height: 80 }} value={profile.education} onChange={handleChange('education')} />

        <label style={labelStyle}>Skills (comma-separated)</label>
        <input
          style={inputStyle}
          placeholder="Python, React, PostgreSQL, ..."
          value={profile.skills}
          onChange={handleChange('skills')}
        />

        <label style={labelStyle}>Resume (paste full text)</label>
        <textarea
          style={{ ...inputStyle, height: 240, fontFamily: 'monospace', fontSize: 13 }}
          value={profile.resume_text}
          onChange={handleChange('resume_text')}
        />

        <button type="submit">Save Profile</button>
        {status && <span style={{ marginLeft: 12 }}>{status}</span>}
      </form>
    </div>
  )
}