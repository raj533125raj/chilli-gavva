"""Y4: two weak roles with their own small exam: the finder of double ideas and the quality checklist."""
import json
from pathlib import Path
import unittest

import niche_topics
import qa_checklist

SAME = """Monthly budget sheet for couples|Couples budget spreadsheet per month
Invoice template for freelancers|Freelancer invoice form in Excel
Wedding guest list tracker|Guest list for weddings, spreadsheet
Habit tracker printable|Printable habits tracking page
Meal planner with grocery list|Weekly meal planning and groceries page
Debt payoff tracker|Tracker to pay off debts
Resume template for nurses|Nurse CV template
Job application tracker|Tracker for job applications
Cleaning checklist by room|Room by room cleaning list
Rental agreement template|Rental contract sample
Teacher grade book|Gradebook for teachers
Dog care log|Pet care log for dogs
Baby feeding log|Log of baby feedings
Study planner for exams|Exam study planning pages
Travel packing list|Packing checklist for trips
Small shop inventory sheet|Inventory spreadsheet for small shops
Car maintenance log|Vehicle maintenance record
Garden planner printable|Printable gardening planner
Savings goal tracker|Tracker for savings goals
Weekly work schedule for staff|Employee shift schedule per week
Expense tracker for freelancers|Freelance expenses tracking sheet
Moving house checklist|Checklist for moving home
Reading log for children|Kids reading log
Workout log printable|Printable exercise log
Bakery order form|Order form for home bakers
Client onboarding checklist|Onboarding list for new clients
Birthday party planner|Planner for birthday parties
Book club notes page|Notes pages for book clubs
Loan payment schedule|Schedule of loan payments
Social media content calendar|Content planning calendar for social media
Tenant move-in checklist|Checklist for tenants moving in
Yearly budget workbook for families|Annual family budget spreadsheet
Puppy vaccination record|Vaccination log for puppies
Photography client contract|Contract for photography customers
Chore chart for kids|Children's chore chart printable
Mileage tracker for delivery drivers|Delivery driver mileage log
Classroom seating plan|Seating chart for the classroom
Sourdough recipe cards|Recipe cards for sourdough
Church volunteer schedule|Volunteer planner for churches
Yoga class attendance sheet|Attendance list for yoga classes
Side business income tracker|Income log for a side business
Medication list for caregivers|Caregiver medication record
Holiday gift budget|Budget for holiday gifts
Etsy order tracker|Order log for Etsy
Plant watering schedule|Watering plan for plants"""
OTHER = """Monthly budget sheet for couples|Wedding budget sheet for couples
Invoice template for freelancers|Resume template for freelancers
Wedding guest list tracker|Wedding vendor payment tracker
Habit tracker printable|Mood tracker printable
Meal planner with grocery list|Pantry inventory list
Debt payoff tracker|Savings goal tracker
Resume template for nurses|Shift planner for nurses
Job application tracker|Job interview question list
Cleaning checklist by room|Paint colour list by room
Rental agreement template|Roommate agreement template
Teacher grade book|Teacher lesson planner
Dog care log|Dog walker client sheet
Baby feeding log|Baby shower planner
Study planner for exams|Student monthly budget
Travel packing list|Travel budget sheet
Small shop inventory sheet|Small shop cash count sheet
Car maintenance log|Mileage log for business trips
Garden planner printable|Seed inventory list
Weekly work schedule for staff|Staff training checklist
Expense tracker for freelancers|Project time log for freelancers
Moving house checklist|House cleaning checklist
Reading log for children|Chore chart for children
Workout log printable|Water intake log printable
Bakery order form|Bakery recipe cost sheet
Client onboarding checklist|Client contract template
Birthday party planner|Birthday gift list
Book club notes page|Bible study notes page
Loan payment schedule|Rent payment receipt
Social media content calendar|2027 wall calendar
Home contents inventory|Home maintenance schedule
Tenant move-in checklist|Tenant payment record
Yearly budget workbook for families|Family chore schedule
Puppy vaccination record|Puppy training log
Photography client contract|Photography price list
Chore chart for kids|Allowance tracker for kids
Mileage tracker for delivery drivers|Delivery route planner
Classroom seating plan|Classroom rules poster
Sourdough recipe cards|Sourdough feeding log
Church volunteer schedule|Church budget sheet
Yoga class attendance sheet|Yoga pose cards
Side business income tracker|Side business idea notes
Medication list for caregivers|Caregiver shift schedule
Holiday gift budget|Holiday card list
Etsy order tracker|Etsy fee calculator
Plant watering schedule|Plant collection inventory
Car log|Care log
Travel planner|Travel packing list
Study planner|Study budget
Weekly planner for teachers|Weekly planner for nurses
Monthly budget for students|Weekly budget for students"""


def pairs(text):
    return [line.split('|') for line in text.split('\n')]


class WeakRolesTest(unittest.TestCase):
    def test_the_same_idea_in_other_words(self):
        found = [niche_topics.similar(a, b) for a, b in pairs(SAME)]
        self.assertGreaterEqual(sum(found) / len(found), 0.9)          # 1 of the first 30 before

    def test_other_ideas_stay_other(self):
        for a, b in pairs(OTHER):
            self.assertFalse(niche_topics.similar(a, b), (a, b))

    def test_the_checklist_sees_more_than_the_form(self):
        drafts = json.loads((Path(__file__).parents[1] / 'tools' / 'brain_judge_exam.json').read_text())['drafts']
        marks = {kind: [qa_checklist.score(d['text'])['score'] for d in drafts if d['weakness'] == kind] for kind in ('', 'thin', 'price nonsense', 'cannot make')}
        good = marks.pop('')
        for kind, bad in marks.items():
            above = sum((g > b) + 0.5 * (g == b) for g in good for b in bad) / len(good) / len(bad)
            self.assertGreater(above, 0.85, kind)                       # 61, 68 and 63 of 100 before


if __name__ == '__main__':
    unittest.main()
