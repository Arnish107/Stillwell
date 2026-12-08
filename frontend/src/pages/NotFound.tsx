import { Link } from 'react-router-dom'
import { PageHeader } from '../components/Page'

export default function NotFound() {
  return (
    <>
      <PageHeader eyebrow="Page not found" title="We couldn't find that page" lede="The address may be mistyped or the page may have moved." />
      <div className="wrap pb-20"><Link to="/" className="btn">Go to the home page</Link></div>
    </>
  )
}
