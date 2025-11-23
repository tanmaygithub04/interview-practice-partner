"""
Resume parser for extracting text and key information from resumes
"""
import PyPDF2
import docx
from typing import Dict, Optional
import re


class ResumeParser:
    """Parse resume files and extract relevant information"""
    
    def parse_file(self, file) -> Dict[str, any]:
        """
        Parse uploaded resume file
        
        Args:
            file: Uploaded file object from Streamlit
            
        Returns:
            Dictionary with parsed resume data
        """
        filename = file.name.lower()
        
        if filename.endswith('.pdf'):
            text = self._extract_pdf_text(file)
        elif filename.endswith('.docx'):
            text = self._extract_docx_text(file)
        elif filename.endswith('.txt'):
            text = file.getvalue().decode('utf-8')
        else:
            raise ValueError(f"Unsupported file format: {filename}")
        
        # Extract structured information
        parsed_data = {
            "raw_text": text,
            "skills": self._extract_skills(text),
            "experience": self._extract_experience(text),
            "projects": self._extract_projects(text),
            "education": self._extract_education(text)
        }
        
        return parsed_data
    
    def _extract_pdf_text(self, file) -> str:
        """Extract text from PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")
    
    def _extract_docx_text(self, file) -> str:
        """Extract text from DOCX file"""
        try:
            doc = docx.Document(file)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading DOCX: {str(e)}")
    
    def _extract_skills(self, text: str) -> list:
        """Extract skills from resume text"""
        # Common skill patterns
        skill_keywords = [
            'python', 'java', 'javascript', 'typescript', 'c\\+\\+', 'react', 'angular',
            'vue', 'node', 'django', 'flask', 'spring', 'docker', 'kubernetes',
            'aws', 'azure', 'gcp', 'sql', 'nosql', 'mongodb', 'postgresql',
            'git', 'ci/cd', 'machine learning', 'data science', 'api', 'rest',
            'graphql', 'microservices', 'agile', 'scrum'
        ]
        
        found_skills = []
        text_lower = text.lower()
        
        for skill in skill_keywords:
            if re.search(r'\b' + skill + r'\b', text_lower):
                found_skills.append(skill.title())
        
        return found_skills[:10]  # Return top 10
    
    def _extract_experience(self, text: str) -> list:
        """Extract work experience sections"""
        experience = []
        
        # Look for common experience section headers
        exp_section = re.search(
            r'(experience|work history|employment)(.*?)(education|skills|projects|$)',
            text,
            re.IGNORECASE | re.DOTALL
        )
        
        if exp_section:
            exp_text = exp_section.group(2)
            # Split by job entries (look for dates or company names)
            jobs = re.split(r'\n(?=\d{4})', exp_text)
            experience = [job.strip() for job in jobs if len(job.strip()) > 20][:3]
        
        return experience
    
    def _extract_projects(self, text: str) -> list:
        """Extract project descriptions"""
        projects = []
        
        # Look for project section
        proj_section = re.search(
            r'(projects?|portfolio)(.*?)(education|skills|experience|$)',
            text,
            re.IGNORECASE | re.DOTALL
        )
        
        if proj_section:
            proj_text = proj_section.group(2)
            # Split by bullet points or project names
            proj_items = re.split(r'\n[-•*]\s*', proj_text)
            projects = [p.strip() for p in proj_items if len(p.strip()) > 20][:3]
        
        return projects
    
    def _extract_education(self, text: str) -> list:
        """Extract education information"""
        education = []
        
        # Look for education section
        edu_section = re.search(
            r'(education|academic)(.*?)(experience|skills|projects|$)',
            text,
            re.IGNORECASE | re.DOTALL
        )
        
        if edu_section:
            edu_text = edu_section.group(2)
            # Look for degree patterns
            degrees = re.findall(
                r'(bachelor|master|phd|b\.s\.|m\.s\.|b\.tech|m\.tech).*',
                edu_text,
                re.IGNORECASE
            )
            education = [deg.strip() for deg in degrees][:2]
        
        return education
    
    def generate_summary(self, parsed_data: Dict) -> str:
        """Generate a brief summary for the interviewer"""
        summary_parts = []
        
        if parsed_data['skills']:
            summary_parts.append(f"Skills: {', '.join(parsed_data['skills'][:5])}")
        
        if parsed_data['experience']:
            summary_parts.append(f"Has {len(parsed_data['experience'])} work experience entries")
        
        if parsed_data['projects']:
            summary_parts.append(f"Lists {len(parsed_data['projects'])} projects")
        
        if parsed_data['education']:
            summary_parts.append(f"Education: {parsed_data['education'][0]}")
        
        return " | ".join(summary_parts) if summary_parts else "Resume uploaded successfully"
