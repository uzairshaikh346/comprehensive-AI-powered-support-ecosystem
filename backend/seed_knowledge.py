"""Script to seed the knowledge base with PropEase property management articles."""

import asyncio
import sys
import os

# Add the current directory to sys.path to allow importing from db
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from db.connection import AsyncSessionLocal
from db.models import KnowledgeBase
from sqlalchemy import select, delete


ARTICLES = [
    {
        "title": "How to Pay Rent Online",
        "category": "Tenant",
        "content": (
            "PropEase offers a streamlined digital payment system designed to make rent collection easy and transparent for both tenants and landlords. "
            "To initiate a payment, log in to your PropEase tenant portal and navigate to the 'Finance' section. From there, you can view your current balance, "
            "upcoming invoices, and payment history. We accept various payment methods, including direct bank transfers (IBAN), credit and debit cards, "
            "and popular local digital wallets. Rent is officially due on the 1st of each month, but we provide a grace period until the 5th. "
            "Payments received after the 10th of the month will incur a 5% late fee penalty, which is automatically added to your next invoice. "
            "For your convenience, you can set up automated recurring payments to ensure you never miss a deadline. This not only helps you maintain "
            "a perfect payment record but also builds your internal credit score within the PropEase ecosystem, making future rental applications "
            "much stronger. If you encounter any technical issues during the checkout process, please capture a screenshot of the error and "
            "contact our billing support team immediately through the in-app chat. Always keep your digital receipts for your records."
        ),
        "tags": ["rent", "payments", "online", "finance"],
    },
    {
        "title": "Maintenance Request Process",
        "category": "Tenant",
        "content": (
            "At PropEase, we take property upkeep seriously to ensure a safe and comfortable living environment for all our residents. "
            "If you notice an issue in your rental unit, such as a plumbing leak, electrical fault, or appliance malfunction, you should "
            "report it immediately via the 'Maintenance' tab in the PropEase mobile app. When submitting a request, please provide a "
            "detailed description of the problem and attach at least two clear photos or a short video. This allows our property managers "
            "to assess the severity and dispatch the right technician. We categorize requests into 'Emergency' (responded to within 4 hours), "
            "'Urgent' (responded to within 24 hours), and 'Routine' (scheduled within 3-5 business days). Emergencies include gas leaks, "
            "total power loss, or major flooding. Please note that tenants are responsible for minor tasks such as changing light bulbs, "
            "cleaning AC filters, and maintaining general cleanliness. If a repair is found to be caused by tenant negligence or misuse, "
            "the repair costs will be billed to the tenant's account. We appreciate your cooperation in keeping our properties in top condition."
        ),
        "tags": ["maintenance", "repairs", "tenant-duty"],
    },
    {
        "title": "Lease Renewal Process",
        "category": "Tenant",
        "content": (
            "As your lease agreement nears its end, PropEase provides a clear and structured renewal process to give you peace of mind. "
            "Approximately 90 days before your lease expires, you will receive an automated notification via email and the PropEase app. "
            "This notification will outline the proposed terms for the new lease period, including any adjustments to the rental amount "
            "based on current market valuations and local index regulations. You are required to provide a formal response indicating your "
            "intent to renew or vacate at least 60 days before the current lease ends. If you choose to renew, our system will generate "
            "a digital lease addendum for your electronic signature. This ensures that all documentation is legally compliant and "
            "instantly archived for your reference. If a response is not received by the 60-day deadline, PropEase reserves the right "
            "to list the property for upcoming availability. Early renewal often allows you to lock in better rates and avoid the "
            "uncertainty of a last-minute move. Our team is available for virtual consultations if you have specific questions about "
            "renewal terms or changes in property policy."
        ),
        "tags": ["lease", "renewal", "contract"],
    },
    {
        "title": "Security Deposit Refund",
        "category": "Tenant",
        "content": (
            "The security deposit is held to ensure that the property is returned in a condition that matches the original move-in state, "
            "excluding normal wear and tear. When you decide to move out, PropEase will schedule a final walkthrough inspection on your "
            "last day of tenancy. To ensure a full refund of your deposit, we recommend that you have the property professionally "
            "cleaned, remove all trash, and repair any tenant-made alterations such as wall hangings or custom paint. Our inspectors "
            "will use the initial 'Move-in Inspection Report' as a benchmark. Common deductions include professional deep cleaning fees, "
            "junk removal, and repairs for significant damage like broken windows or deep carpet stains. Once the inspection is complete, "
            "an itemized statement will be generated within 15 business days. Any remaining balance will be transferred directly to your "
            "nominated bank account. If you wish to dispute any deductions, you must submit a written appeal with supporting evidence "
            "within 7 days of receiving the statement. Transparent communication during the move-out process is the best way to ensure "
            "a timely and complete return of your security funds."
        ),
        "tags": ["deposit", "refund", "move-out"],
    },
    {
        "title": "Tenant Rights and Responsibilities",
        "category": "Tenant",
        "content": (
            "Understanding your rights and responsibilities is essential for a successful and stress-free tenancy with PropEase. "
            "As a tenant, you have the right to a habitable and safe home, the right to privacy (we will provide 24-hour notice before "
            "any non-emergency entry), and the right to prompt repairs for essential services. In return, your responsibilities include "
            "paying rent on time, following community noise ordinances, and notifying us promptly of any property damage. Subletting "
            "is strictly prohibited unless you have received written consent from PropEase management. You are also expected to "
            "maintain the property in a clean and sanitary condition. For those with pets, please ensure you have a signed pet "
            "addendum on file and that you follow all local leash and waste disposal laws. Major alterations to the property, "
            "such as painting walls or changing locks, require prior written approval. By adhering to these guidelines, you help "
            "maintain the property's value and ensure a positive relationship with your property manager. We encourage all tenants "
            "to read their full lease agreement thoroughly to understand the specific legal obligations and protections provided "
            "under local housing laws."
        ),
        "tags": ["rights", "responsibilities", "legal"],
    },
    {
        "title": "Listing Your Property",
        "category": "Landlord",
        "content": (
            "Listing your property with PropEase is the fastest way to find high-quality tenants and maximize your rental yield. "
            "To get started, log in to the Landlord Portal and select 'Create Listing.' You will be prompted to provide essential "
            "details such as location, square footage, number of bedrooms/bathrooms, and any unique features like a pool or "
            "renovated kitchen. High-quality visuals are crucial; we recommend uploading at least 15 high-resolution photos and "
            "a 3D virtual tour if available. PropEase also offers professional photography services to help your listing stand out. "
            "You must upload digital copies of your ownership documents (Title Deed) and a valid ID for verification. Once "
            "submitted, our team will conduct a market analysis to suggest an optimal rental price based on similar properties "
            "in the area. Your listing will then be promoted across the PropEase network and major real estate portals. "
            "You can track performance metrics, such as view counts and lead volume, directly from your dashboard. Efficient "
            "listing management is the first step toward a profitable and low-vacancy investment journey with our platform."
        ),
        "tags": ["listing", "landlord", "marketing"],
    },
    {
        "title": "Tenant Screening Process",
        "category": "Landlord",
        "content": (
            "At PropEase, we believe that a great tenancy starts with a great tenant. That's why we implement a rigorous "
            "screening process for every applicant. Our screening includes a comprehensive credit check, income verification "
            "(we typically require an income-to-rent ratio of at least 3:1), and a review of past rental history. We also "
            "conduct identity verification and criminal background checks where permitted by law. Our system automatically "
            "contacts previous landlords to ask about payment history and property care. As a landlord, you will receive "
            "a detailed 'Applicant Report' for each candidate, summarizing these findings and providing a PropEase 'Tenant "
            "Score.' This data-driven approach removes emotion from the selection process and significantly reduces the risk "
            "of late payments or property damage. While the final decision to accept or decline a tenant rests with you, "
            "our experts are available to discuss the findings and help you choose the candidate that best aligns with "
            "your property goals. Proper screening is the single most effective way to ensure a stable and long-term "
            "rental income for your investment property."
        ),
        "tags": ["screening", "tenants", "background-check"],
    },
    {
        "title": "Rent Collection and Late Fees",
        "category": "Landlord",
        "content": (
            "PropEase removes the stress of rent collection by automating the entire process. Tenants are sent automated "
            "reminders and invoices, and payments are collected through our secure online portal. Once funds are received, "
            "they are typically disbursed to your nominated bank account within 2-3 business days. Our system is programmed "
            "to strictly enforce the lease terms regarding deadlines. If a payment is not received by the 5th of the month, "
            "the system automatically issues a late notice. If the 10th passes without payment, a 5% late fee is applied "
            "and added to the tenant's balance. In cases of persistent non-payment, PropEase provides structured 'Notice to "
            "Pay or Quit' templates and can facilitate legal escalation if necessary. Landlords can view real-time collection "
            "status and historical reports through the portal, making tax season and financial planning much easier. By "
            "standardizing these financial interactions, we maintain a professional distance between you and the tenant, "
            "ensuring that the business relationship remains focused on the contract. This automated approach ensures "
            "consistent cash flow and reduces the administrative burden of property management."
        ),
        "tags": ["rent", "collection", "late-fees"],
    },
    {
        "title": "Property Maintenance Responsibilities",
        "category": "Landlord",
        "content": (
            "Managing property maintenance is a critical responsibility for any landlord, and PropEase is here to help you "
            "stay on top of it. Landlords are legally responsible for maintaining the structural integrity of the property "
            "and ensuring that all essential services—such as water, electricity, and heating/cooling systems—are in good "
            "working order. This includes major plumbing repairs, roof leaks, and electrical safety. We recommend that "
            "landlords set aside approximately 10-15% of their annual rental income for ongoing maintenance and unexpected "
            "repairs. PropEase's network of vetted contractors is available to handle everything from routine inspections "
            "to emergency fixes. When a maintenance request is submitted by a tenant, you will be notified via the portal "
            "with a quote for the work. You can approve repairs with a single click, and the costs can be deducted "
            "automatically from your next rental disbursement. Regular preventive maintenance, such as annual AC "
            "servicing and gutter cleaning, is highly encouraged to protect the long-term value of your asset and "
            "keep your tenants satisfied, which leads to better lease renewal rates."
        ),
        "tags": ["maintenance", "landlord", "repairs"],
    },
    {
        "title": "Ending a Tenancy",
        "category": "Landlord",
        "content": (
            "When a tenancy ends, PropEase ensures a professional and efficient transition to minimize your vacancy time. "
            "The process begins when either you or the tenant provides the required notice (typically 60-90 days). Once "
            "notice is served, we immediately begin marketing the property to find a replacement tenant, often securing a "
            "new lease before the current one expires. On the final day of the lease, our team conducts a thorough 'Move-out "
            "Inspection.' We document the property's condition with photos and notes, comparing it to the original 'Move-in "
            "Report.' We handle the collection of all keys and ensure that the tenant has cleared all utility bills. If "
            "any damages beyond normal wear and tear are found, we provide you with an itemized list of repair costs "
            "to be deducted from the security deposit. Our goal is to return the property to you (or the next tenant) "
            "in pristine condition. A well-managed move-out process is essential for protecting your investment and "
            "ensuring that the transition between tenants is seamless, profitable, and free of legal complications."
        ),
        "tags": ["termination", "move-out", "vacancy"],
    },
    {
        "title": "Property Buying Process in Pakistan",
        "category": "Buyer",
        "content": (
            "Navigating the property market in Pakistan requires a clear understanding of the local legal and administrative "
            "landscape. The process generally begins with a 'Token Money' payment to secure the property, followed by a "
            "formal 'Agreement to Sell' on stamp paper. Buyers must then conduct thorough due diligence, which includes "
            "verifying the title deed (Fard) at the local land registry or the allotment letter at the relevant housing "
            "authority (like DHA or Bahria Town). You must ensure that the property has a clear 'No Objection Certificate' "
            "(NOC) and that all previous utility bills and property taxes have been paid in full. The final transfer "
            "of ownership takes place at the Registrar's office or the authority's transfer office, where the 'Sale Deed' "
            "is executed and biometric verification is performed. Buyers are responsible for paying various taxes, "
            "including Stamp Duty, CVT, and the Advance Tax (FBR). PropEase provides end-to-end support, connecting "
            "you with legal experts and authorized agents to ensure that your purchase is secure, compliant, and "
            "transparent. Whether you are buying a plot, a house, or a commercial space, we ensure every step is documented."
        ),
        "tags": ["buying", "pakistan", "legal", "process"],
    },
    {
        "title": "Mortgage and Financing Options",
        "category": "Buyer",
        "content": (
            "Securing a mortgage is an increasingly popular way to finance property purchases in Pakistan. Most major "
            "banks offer home financing solutions with tenures ranging from 5 to 20 years. To qualify, you generally "
            "need a stable income (either salaried or business-based), a good credit score (CIB report), and a "
            "minimum down payment of 20-30% of the property's value. Banks will perform their own independent "
            "valuation and legal vetting of the property before approving the loan. It's important to understand the "
            "difference between 'Fixed' and 'Floating' interest rates, as the latter can change based on the central "
            "bank's policy rate (KIBOR). Some banks also offer Shariah-compliant 'Islamic Financing' models based on "
            "co-ownership (Musharaka). PropEase partners with leading financial institutions to help you find the best "
            "rates and navigate the application process. We recommend getting a 'Pre-approval' letter before you "
            "start your property search, as this gives you a clear budget and makes you a more serious contender in "
            "the eyes of sellers. Financing can turn your dream of homeownership into a reality while preserving "
            "your liquidity."
        ),
        "tags": ["mortgage", "finance", "loans"],
    },
    {
        "title": "Property Valuation Guide",
        "category": "Buyer",
        "content": (
            "An accurate property valuation is the cornerstone of a smart real estate investment. At PropEase, we use "
            "a combination of historical data, current market trends, and physical inspections to determine a property's "
            "fair market value. Key factors that influence valuation include location (proximity to main roads, "
            "parks, and commercial areas), plot size, construction quality, and the age of the building. In Pakistan, "
            "valuations can also be affected by the 'Development Status' of a society; for example, a plot with "
            "possession is worth significantly more than one in an un-developed phase. We also consider 'Externalities' "
            "like planned infrastructure projects or upcoming shopping malls in the vicinity. For buyers, a professional "
            "valuation report helps in negotiating a fair price and is often a requirement for securing bank financing. "
            "For sellers, it ensures that the property is priced competitively to attract buyers without leaving money "
            "on the table. Our valuation experts provide detailed reports that include 'Comparative Market Analysis' "
            "(CMA), showing what similar properties have recently sold for in your specific sector."
        ),
        "tags": ["valuation", "price", "market-analysis"],
    },
    {
        "title": "Legal Documents for Property Purchase",
        "category": "Buyer",
        "content": (
            "The security of your property investment depends entirely on the accuracy and completeness of the legal "
            "documentation. The primary document of ownership is the 'Title Deed' (Registry) or the 'Allotment Letter' "
            "issued by a housing authority. During a purchase, you must verify the 'Chain of Title' to ensure that the "
            "seller has the legal right to transfer the property. Other crucial documents include the 'Non-Encumbrance "
            "Certificate' (confirming no existing mortgages or liens), the 'Site Plan' (verifying boundaries), and "
            "the 'NOC' from the relevant society or municipal committee. For built properties, you should also "
            "request the 'Approved Building Plan' and the 'Completion Certificate.' All financial transactions "
            "should be backed by 'Pay Orders' or 'Crossed Cheques' to maintain a paper trail, and the 'Agreement "
            "to Sell' should clearly state the terms and penalties for default. PropEase's legal verification "
            "service meticulously checks every document against government records to protect you from fraud "
            "and ensure a clean transfer of title. Never rush the documentation phase; it is the most critical "
            "part of any real estate transaction."
        ),
        "tags": ["legal", "documents", "verification"],
    },
    {
        "title": "Emergency Contact and Support Hours",
        "category": "General",
        "content": (
            "PropEase is committed to providing exceptional support to our community of tenants, landlords, and buyers. "
            "Our general support hours are Monday through Saturday, from 9:00 AM to 6:00 PM. During these hours, you can "
            "reach our team via phone, email, or our in-app live chat for assistance with billing, lease queries, or "
            "technical issues. For non-urgent inquiries, we aim for a response time of under 4 hours. However, we "
            "recognize that property emergencies can happen at any time. We maintain a 24/7 'Emergency Response Line' "
            "specifically for critical issues such as major plumbing floods, gas leaks, electrical fires, or "
            "security breaches. Our emergency team is trained to provide immediate advice and dispatch on-call "
            "technicians if necessary. Please note that the emergency line is reserved for life-safety or "
            "property-threatening situations only; routine maintenance requests should be logged through the "
            "standard portal. For physical consultations or document handovers, our regional offices are "
            "available by appointment. Your comfort and safety are our top priorities, and we have built "
            "our support infrastructure to ensure you are never more than a call away from professional help."
        ),
        "tags": ["emergency", "contact", "support"],
    },
]


async def seed_knowledge_base():
    """Seed the database with knowledge base articles."""
    async with AsyncSessionLocal() as session:
        # 1. Clear existing articles to ensure a clean rebrand
        print("Cleaning up existing knowledge base articles...")
        await session.execute(delete(KnowledgeBase))
        
        # 2. Insert new real estate articles
        inserted_count = 0
        for article_data in ARTICLES:
            article = KnowledgeBase(
                title=article_data["title"],
                content=article_data["content"],
                category=article_data["category"],
                tags=article_data["tags"],
                is_active=True,
            )
            session.add(article)
            inserted_count += 1

        await session.commit()
        print(f"Successfully inserted {inserted_count} PropEase articles into the knowledge base.")


if __name__ == "__main__":
    asyncio.run(seed_knowledge_base())
